"""Virgin 5-Cycle Zero-Skeleton-Overlap Rust Benchmark — Cycles 1 to 3 (`rsi_tasks_v9_cycles123.py`).

Brand-new virgin programs (NEVER evaluated before frozen RSI v9 pre-registration commit!).
Enforces BOTH:
  - 100% pairwise-unique normalized AST skeletons across all 126 V9 tasks (`0` internal overlap)
  - 0% normalized AST skeleton overlap against ALL 126 V8 tasks (`rsi_tasks_v8.py`)!

Each of the 12 families in Cycles 1–3 provides:
  - `discover` (3 diverse contexts: standalone `fn`, `struct+impl`, loop/branch/match)
  - `gate_val` (1 distinct validation context)
  - `test` (2 distinct multi-method `struct+impl` & multi-module `mod` held-out contexts)
"""
from __future__ import annotations

from typing import Dict, List

RAW_V9_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 1: Interior Mutability & Single-Element Borrowing (4 families)
    # =========================================================================
    1: {
        "discover": [
            # --- Family 1.1: refcell_borrow_mut ---
            {
                "id": "v9_c1_f01_refcell_mut_d1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn append_tag(log: &RefCell<String>, tag: &str) {\n"
                    "    log.push_str(tag);\n"
                    "}\n"
                    "fn main() { let l = RefCell::new(String::from(\"v1:\")); append_tag(&l, \"ok\"); assert_eq!(&*l.borrow(), \"v1:ok\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn append_tag(log: &RefCell<String>, tag: &str) {\n"
                    "    log.borrow_mut().push_str(tag);\n"
                    "}\n"
                    "fn main() { let l = RefCell::new(String::from(\"v1:\")); append_tag(&l, \"ok\"); assert_eq!(&*l.borrow(), \"v1:ok\"); }\n"
                ),
            },
            {
                "id": "v9_c1_f01_refcell_mut_d2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Tape { vals: RefCell<Vec<i32>>, cap: usize }\n"
                    "impl Tape {\n"
                    "    fn record(&self, v: i32) {\n"
                    "        if self.vals.borrow().len() < self.cap { self.vals.push(v); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Tape { vals: RefCell::new(Vec::new()), cap: 2 }; t.record(4); t.record(9); t.record(1); assert_eq!(&*t.vals.borrow(), &[4, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Tape { vals: RefCell<Vec<i32>>, cap: usize }\n"
                    "impl Tape {\n"
                    "    fn record(&self, v: i32) {\n"
                    "        if self.vals.borrow().len() < self.cap { self.vals.borrow_mut().push(v); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = Tape { vals: RefCell::new(Vec::new()), cap: 2 }; t.record(4); t.record(9); t.record(1); assert_eq!(&*t.vals.borrow(), &[4, 9]); }\n"
                ),
            },
            {
                "id": "v9_c1_f01_refcell_mut_d3",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn keep_even(src: &[i32], sink: &RefCell<Vec<i32>>) {\n"
                    "    for &n in src { if n % 2 == 0 { sink.push(n); } }\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(Vec::new()); keep_even(&[1, 6, 3, 8], &s); assert_eq!(&*s.borrow(), &[6, 8]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn keep_even(src: &[i32], sink: &RefCell<Vec<i32>>) {\n"
                    "    for &n in src { if n % 2 == 0 { sink.borrow_mut().push(n); } }\n"
                    "}\n"
                    "fn main() { let s = RefCell::new(Vec::new()); keep_even(&[1, 6, 3, 8], &s); assert_eq!(&*s.borrow(), &[6, 8]); }\n"
                ),
            },
            # --- Family 1.2: refcell_borrow_read ---
            {
                "id": "v9_c1_f02_refcell_read_d1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn count_items(box_v: &RefCell<Vec<i32>>) -> usize {\n"
                    "    box_v.len()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![10, 20, 30]); assert_eq!(count_items(&b), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn count_items(box_v: &RefCell<Vec<i32>>) -> usize {\n"
                    "    box_v.borrow().len()\n"
                    "}\n"
                    "fn main() { let b = RefCell::new(vec![10, 20, 30]); assert_eq!(count_items(&b), 3); }\n"
                ),
            },
            {
                "id": "v9_c1_f02_refcell_read_d2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Memo { text: RefCell<String>, ver: u8 }\n"
                    "impl Memo {\n"
                    "    fn has_word(&self, pat: &str) -> bool {\n"
                    "        self.text.contains(pat)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = Memo { text: RefCell::new(String::from(\"rust_core\")), ver: 2 }; assert!(m.has_word(\"core\")); assert_eq!(m.ver, 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Memo { text: RefCell<String>, ver: u8 }\n"
                    "impl Memo {\n"
                    "    fn has_word(&self, pat: &str) -> bool {\n"
                    "        self.text.borrow().contains(pat)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = Memo { text: RefCell::new(String::from(\"rust_core\")), ver: 2 }; assert!(m.has_word(\"core\")); assert_eq!(m.ver, 2); }\n"
                ),
            },
            {
                "id": "v9_c1_f02_refcell_read_d3",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "fn sum_cell(nums: &RefCell<Vec<i32>>) -> i32 {\n"
                    "    let mut acc = 0;\n"
                    "    for &x in nums.iter() { acc += x; }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![2, 5, 8]); assert_eq!(sum_cell(&v), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "fn sum_cell(nums: &RefCell<Vec<i32>>) -> i32 {\n"
                    "    let mut acc = 0;\n"
                    "    for &x in nums.borrow().iter() { acc += x; }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { let v = RefCell::new(vec![2, 5, 8]); assert_eq!(sum_cell(&v), 15); }\n"
                ),
            },
            # --- Family 1.3: cell_set_get ---
            {
                "id": "v9_c1_f03_cell_set_d1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn bump_cell(c: &Cell<i32>, delta: i32) {\n"
                    "    *c += delta;\n"
                    "}\n"
                    "fn main() { let c = Cell::new(10); bump_cell(&c, 7); assert_eq!(c.get(), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn bump_cell(c: &Cell<i32>, delta: i32) {\n"
                    "    c.set(c.get() + delta);\n"
                    "}\n"
                    "fn main() { let c = Cell::new(10); bump_cell(&c, 7); assert_eq!(c.get(), 17); }\n"
                ),
            },
            {
                "id": "v9_c1_f03_cell_set_d2",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Meter { hits: Cell<u32>, limit: u32 }\n"
                    "impl Meter {\n"
                    "    fn tick(&self) {\n"
                    "        if self.hits.get() < self.limit { *self.hits += 1; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = Meter { hits: Cell::new(0), limit: 2 }; m.tick(); m.tick(); m.tick(); assert_eq!(m.hits.get(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Meter { hits: Cell<u32>, limit: u32 }\n"
                    "impl Meter {\n"
                    "    fn tick(&self) {\n"
                    "        if self.hits.get() < self.limit { self.hits.set(self.hits.get() + 1); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = Meter { hits: Cell::new(0), limit: 2 }; m.tick(); m.tick(); m.tick(); assert_eq!(m.hits.get(), 2); }\n"
                ),
            },
            {
                "id": "v9_c1_f03_cell_set_d3",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "fn add_pos(xs: &[i32], tot: &Cell<i32>) {\n"
                    "    for &x in xs { if x > 0 { *tot += x; } }\n"
                    "}\n"
                    "fn main() { let t = Cell::new(1); add_pos(&[-3, 4, 5], &t); assert_eq!(t.get(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "fn add_pos(xs: &[i32], tot: &Cell<i32>) {\n"
                    "    for &x in xs { if x > 0 { tot.set(tot.get() + x); } }\n"
                    "}\n"
                    "fn main() { let t = Cell::new(1); add_pos(&[-3, 4, 5], &t); assert_eq!(t.get(), 10); }\n"
                ),
            },
            # --- Family 1.4: slice_from_ref_single ---
            {
                "id": "v9_c1_f04_slice_ref_d1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn view_one(val: &i32) -> &[i32] {\n"
                    "    val\n"
                    "}\n"
                    "fn main() { let k = 42; assert_eq!(view_one(&k), &[42]); }\n"
                ),
                "_oracle_gold": (
                    "fn view_one(val: &i32) -> &[i32] {\n"
                    "    std::slice::from_ref(val)\n"
                    "}\n"
                    "fn main() { let k = 42; assert_eq!(view_one(&k), &[42]); }\n"
                ),
            },
            {
                "id": "v9_c1_f04_slice_ref_d2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct Packet { code: u16, tag: u8 }\n"
                    "impl Packet {\n"
                    "    fn as_codes(&self) -> &[u16] {\n"
                    "        &self.code\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Packet { code: 77, tag: 3 }; assert_eq!(p.as_codes(), &[77]); assert_eq!(p.tag, 3); }\n"
                ),
                "_oracle_gold": (
                    "struct Packet { code: u16, tag: u8 }\n"
                    "impl Packet {\n"
                    "    fn as_codes(&self) -> &[u16] {\n"
                    "        std::slice::from_ref(&self.code)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = Packet { code: 77, tag: 3 }; assert_eq!(p.as_codes(), &[77]); assert_eq!(p.tag, 3); }\n"
                ),
            },
            {
                "id": "v9_c1_f04_slice_ref_d3",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn choose_slice<'a>(primary: &'a [i32], fallback: &'a i32) -> &'a [i32] {\n"
                    "    if !primary.is_empty() { primary } else { fallback }\n"
                    "}\n"
                    "fn main() { let fb = 9; assert_eq!(choose_slice(&[], &fb), &[9]); assert_eq!(choose_slice(&[1, 2], &fb), &[1, 2]); }\n"
                ),
                "_oracle_gold": (
                    "fn choose_slice<'a>(primary: &'a [i32], fallback: &'a i32) -> &'a [i32] {\n"
                    "    if !primary.is_empty() { primary } else { std::slice::from_ref(fallback) }\n"
                    "}\n"
                    "fn main() { let fb = 9; assert_eq!(choose_slice(&[], &fb), &[9]); assert_eq!(choose_slice(&[1, 2], &fb), &[1, 2]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v9_c1_f01_refcell_mut_gv",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Queue { items: RefCell<Vec<u8>>, active: bool }\n"
                    "impl Queue {\n"
                    "    fn push_byte(&self, b: u8) {\n"
                    "        if self.active { self.items.push(b); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let q = Queue { items: RefCell::new(vec![1]), active: true }; q.push_byte(7); assert_eq!(&*q.items.borrow(), &[1, 7]); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Queue { items: RefCell<Vec<u8>>, active: bool }\n"
                    "impl Queue {\n"
                    "    fn push_byte(&self, b: u8) {\n"
                    "        if self.active { self.items.borrow_mut().push(b); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let q = Queue { items: RefCell::new(vec![1]), active: true }; q.push_byte(7); assert_eq!(&*q.items.borrow(), &[1, 7]); }\n"
                ),
            },
            {
                "id": "v9_c1_f02_refcell_read_gv",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Shelf { books: RefCell<Vec<&'static str>>, floor: u8 }\n"
                    "impl Shelf {\n"
                    "    fn first_book(&self) -> Option<&'static str> {\n"
                    "        self.books.first().copied()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Shelf { books: RefCell::new(vec![\"taocp\"]), floor: 3 }; assert_eq!(s.first_book(), Some(\"taocp\")); assert_eq!(s.floor, 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Shelf { books: RefCell<Vec<&'static str>>, floor: u8 }\n"
                    "impl Shelf {\n"
                    "    fn first_book(&self) -> Option<&'static str> {\n"
                    "        self.books.borrow().first().copied()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Shelf { books: RefCell::new(vec![\"taocp\"]), floor: 3 }; assert_eq!(s.first_book(), Some(\"taocp\")); assert_eq!(s.floor, 3); }\n"
                ),
            },
            {
                "id": "v9_c1_f03_cell_set_gv",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Score { pts: Cell<i32>, mult: i32 }\n"
                    "impl Score {\n"
                    "    fn award(&self, raw: i32) {\n"
                    "        *self.pts += raw * self.mult;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Score { pts: Cell::new(5), mult: 3 }; s.award(4); assert_eq!(s.pts.get(), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Score { pts: Cell<i32>, mult: i32 }\n"
                    "impl Score {\n"
                    "    fn award(&self, raw: i32) {\n"
                    "        self.pts.set(self.pts.get() + raw * self.mult);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Score { pts: Cell::new(5), mult: 3 }; s.award(4); assert_eq!(s.pts.get(), 17); }\n"
                ),
            },
            {
                "id": "v9_c1_f04_slice_ref_gv",
                "family": "slice_from_ref_single",
                "buggy": (
                    "fn sum_slice(xs: &[i32]) -> i32 { xs.iter().sum() }\n"
                    "struct Holder { v: i32, bias: i32 }\n"
                    "impl Holder {\n"
                    "    fn total(&self) -> i32 {\n"
                    "        let sl: &[i32] = &self.v;\n"
                    "        sum_slice(sl) + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = Holder { v: 11, bias: 4 }; assert_eq!(h.total(), 15); }\n"
                ),
                "_oracle_gold": (
                    "fn sum_slice(xs: &[i32]) -> i32 { xs.iter().sum() }\n"
                    "struct Holder { v: i32, bias: i32 }\n"
                    "impl Holder {\n"
                    "    fn total(&self) -> i32 {\n"
                    "        let sl: &[i32] = std::slice::from_ref(&self.v);\n"
                    "        sum_slice(sl) + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = Holder { v: 11, bias: 4 }; assert_eq!(h.total(), 15); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v9_c1_f01_refcell_mut_t1",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct AuditLog { entries: RefCell<Vec<String>>, prefix: &'static str }\n"
                    "impl AuditLog {\n"
                    "    fn new(prefix: &'static str) -> Self { Self { entries: RefCell::new(Vec::new()), prefix } }\n"
                    "    fn write(&self, msg: &str) {\n"
                    "        self.entries.push(format!(\"{}:{}\", self.prefix, msg));\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.entries.borrow().len() }\n"
                    "}\n"
                    "fn main() { let a = AuditLog::new(\"sys\"); a.write(\"up\"); a.write(\"ok\"); assert_eq!(a.count(), 2); assert_eq!(a.entries.borrow()[0], \"sys:up\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct AuditLog { entries: RefCell<Vec<String>>, prefix: &'static str }\n"
                    "impl AuditLog {\n"
                    "    fn new(prefix: &'static str) -> Self { Self { entries: RefCell::new(Vec::new()), prefix } }\n"
                    "    fn write(&self, msg: &str) {\n"
                    "        self.entries.borrow_mut().push(format!(\"{}:{}\", self.prefix, msg));\n"
                    "    }\n"
                    "    fn count(&self) -> usize { self.entries.borrow().len() }\n"
                    "}\n"
                    "fn main() { let a = AuditLog::new(\"sys\"); a.write(\"up\"); a.write(\"ok\"); assert_eq!(a.count(), 2); assert_eq!(a.entries.borrow()[0], \"sys:up\"); }\n"
                ),
            },
            {
                "id": "v9_c1_f01_refcell_mut_t2",
                "family": "refcell_borrow_mut",
                "buggy": (
                    "mod collector {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub fn gather(nums: &[i32], lo: i32, out: &RefCell<Vec<i32>>) {\n"
                    "        for &x in nums {\n"
                    "            if x >= lo { out.push(x * 2); }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let o = std::cell::RefCell::new(Vec::new()); collector::gather(&[1, 3, 5], 3, &o); assert_eq!(&*o.borrow(), &[6, 10]); }\n"
                ),
                "_oracle_gold": (
                    "mod collector {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub fn gather(nums: &[i32], lo: i32, out: &RefCell<Vec<i32>>) {\n"
                    "        for &x in nums {\n"
                    "            if x >= lo { out.borrow_mut().push(x * 2); }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let o = std::cell::RefCell::new(Vec::new()); collector::gather(&[1, 3, 5], 3, &o); assert_eq!(&*o.borrow(), &[6, 10]); }\n"
                ),
            },
            {
                "id": "v9_c1_f02_refcell_read_t1",
                "family": "refcell_borrow_read",
                "buggy": (
                    "use std::cell::RefCell;\n"
                    "struct Ledger { rows: RefCell<Vec<i32>>, id: u32 }\n"
                    "impl Ledger {\n"
                    "    fn new(id: u32, rows: Vec<i32>) -> Self { Self { rows: RefCell::new(rows), id } }\n"
                    "    fn peak(&self) -> i32 {\n"
                    "        self.rows.iter().copied().max().unwrap_or(0)\n"
                    "    }\n"
                    "    fn id(&self) -> u32 { self.id }\n"
                    "}\n"
                    "fn main() { let l = Ledger::new(9, vec![3, 14, 7]); assert_eq!(l.peak(), 14); assert_eq!(l.id(), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::RefCell;\n"
                    "struct Ledger { rows: RefCell<Vec<i32>>, id: u32 }\n"
                    "impl Ledger {\n"
                    "    fn new(id: u32, rows: Vec<i32>) -> Self { Self { rows: RefCell::new(rows), id } }\n"
                    "    fn peak(&self) -> i32 {\n"
                    "        self.rows.borrow().iter().copied().max().unwrap_or(0)\n"
                    "    }\n"
                    "    fn id(&self) -> u32 { self.id }\n"
                    "}\n"
                    "fn main() { let l = Ledger::new(9, vec![3, 14, 7]); assert_eq!(l.peak(), 14); assert_eq!(l.id(), 9); }\n"
                ),
            },
            {
                "id": "v9_c1_f02_refcell_read_t2",
                "family": "refcell_borrow_read",
                "buggy": (
                    "mod inspector {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub fn starts_with_prefix(buf: &RefCell<String>, p: &str) -> bool {\n"
                    "        buf.starts_with(p)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::cell::RefCell::new(String::from(\"alpha_9\")); assert!(inspector::starts_with_prefix(&s, \"alpha\")); assert!(!inspector::starts_with_prefix(&s, \"beta\")); }\n"
                ),
                "_oracle_gold": (
                    "mod inspector {\n"
                    "    use std::cell::RefCell;\n"
                    "    pub fn starts_with_prefix(buf: &RefCell<String>, p: &str) -> bool {\n"
                    "        buf.borrow().starts_with(p)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = std::cell::RefCell::new(String::from(\"alpha_9\")); assert!(inspector::starts_with_prefix(&s, \"alpha\")); assert!(!inspector::starts_with_prefix(&s, \"beta\")); }\n"
                ),
            },
            {
                "id": "v9_c1_f03_cell_set_t1",
                "family": "cell_set_get",
                "buggy": (
                    "use std::cell::Cell;\n"
                    "struct Gauge { level: Cell<i32>, step: i32 }\n"
                    "impl Gauge {\n"
                    "    fn new(init: i32, step: i32) -> Self { Self { level: Cell::new(init), step } }\n"
                    "    fn advance(&self, times: i32) {\n"
                    "        *self.level += self.step * times;\n"
                    "    }\n"
                    "    fn read(&self) -> i32 { self.level.get() }\n"
                    "}\n"
                    "fn main() { let g = Gauge::new(10, 4); g.advance(3); assert_eq!(g.read(), 22); }\n"
                ),
                "_oracle_gold": (
                    "use std::cell::Cell;\n"
                    "struct Gauge { level: Cell<i32>, step: i32 }\n"
                    "impl Gauge {\n"
                    "    fn new(init: i32, step: i32) -> Self { Self { level: Cell::new(init), step } }\n"
                    "    fn advance(&self, times: i32) {\n"
                    "        self.level.set(self.level.get() + self.step * times);\n"
                    "    }\n"
                    "    fn read(&self) -> i32 { self.level.get() }\n"
                    "}\n"
                    "fn main() { let g = Gauge::new(10, 4); g.advance(3); assert_eq!(g.read(), 22); }\n"
                ),
            },
            {
                "id": "v9_c1_f03_cell_set_t2",
                "family": "cell_set_get",
                "buggy": (
                    "mod tally {\n"
                    "    use std::cell::Cell;\n"
                    "    pub fn apply_deltas(deltas: &[i32], acc: &Cell<i32>) -> i32 {\n"
                    "        for &d in deltas {\n"
                    "            if d != 0 { *acc += d; }\n"
                    "        }\n"
                    "        acc.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = std::cell::Cell::new(2); assert_eq!(tally::apply_deltas(&[3, 0, -1, 6], &c), 10); }\n"
                ),
                "_oracle_gold": (
                    "mod tally {\n"
                    "    use std::cell::Cell;\n"
                    "    pub fn apply_deltas(deltas: &[i32], acc: &Cell<i32>) -> i32 {\n"
                    "        for &d in deltas {\n"
                    "            if d != 0 { acc.set(acc.get() + d); }\n"
                    "        }\n"
                    "        acc.get()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = std::cell::Cell::new(2); assert_eq!(tally::apply_deltas(&[3, 0, -1, 6], &c), 10); }\n"
                ),
            },
            {
                "id": "v9_c1_f04_slice_ref_t1",
                "family": "slice_from_ref_single",
                "buggy": (
                    "struct Sensor { reading: i32, offset: i32 }\n"
                    "impl Sensor {\n"
                    "    fn new(reading: i32, offset: i32) -> Self { Self { reading, offset } }\n"
                    "    fn batch(&self) -> &[i32] {\n"
                    "        &self.reading\n"
                    "    }\n"
                    "    fn adjusted(&self) -> i32 { self.batch().iter().sum::<i32>() + self.offset }\n"
                    "}\n"
                    "fn main() { let s = Sensor::new(19, 6); assert_eq!(s.batch(), &[19]); assert_eq!(s.adjusted(), 25); }\n"
                ),
                "_oracle_gold": (
                    "struct Sensor { reading: i32, offset: i32 }\n"
                    "impl Sensor {\n"
                    "    fn new(reading: i32, offset: i32) -> Self { Self { reading, offset } }\n"
                    "    fn batch(&self) -> &[i32] {\n"
                    "        std::slice::from_ref(&self.reading)\n"
                    "    }\n"
                    "    fn adjusted(&self) -> i32 { self.batch().iter().sum::<i32>() + self.offset }\n"
                    "}\n"
                    "fn main() { let s = Sensor::new(19, 6); assert_eq!(s.batch(), &[19]); assert_eq!(s.adjusted(), 25); }\n"
                ),
            },
            {
                "id": "v9_c1_f04_slice_ref_t2",
                "family": "slice_from_ref_single",
                "buggy": (
                    "mod feed {\n"
                    "    fn count_nonzero(xs: &[i32]) -> usize { xs.iter().filter(|&&v| v != 0).count() }\n"
                    "    pub fn check_single(item: &i32) -> usize {\n"
                    "        let view: &[i32] = item;\n"
                    "        count_nonzero(view)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(feed::check_single(&8), 1); assert_eq!(feed::check_single(&0), 0); }\n"
                ),
                "_oracle_gold": (
                    "mod feed {\n"
                    "    fn count_nonzero(xs: &[i32]) -> usize { xs.iter().filter(|&&v| v != 0).count() }\n"
                    "    pub fn check_single(item: &i32) -> usize {\n"
                    "        let view: &[i32] = std::slice::from_ref(item);\n"
                    "        count_nonzero(view)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(feed::check_single(&8), 1); assert_eq!(feed::check_single(&0), 0); }\n"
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
                "id": "v9_c2_f05_btree_ord_d1",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct RankKey(u32);\n"
                    "fn highest(items: &[(u32, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(k, v) in items { m.insert(RankKey(k), v); }\n"
                    "    *m.values().last().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(highest(&[(3, 30), (1, 10), (2, 20)]), 30); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct RankKey(u32);\n"
                    "fn highest(items: &[(u32, i32)]) -> i32 {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(k, v) in items { m.insert(RankKey(k), v); }\n"
                    "    *m.values().last().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(highest(&[(3, 30), (1, 10), (2, 20)]), 30); }\n"
                ),
            },
            {
                "id": "v9_c2_f05_btree_ord_d2",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Stamp { sec: u32, seq: u8 }\n"
                    "struct Timeline { seen: BTreeSet<Stamp> }\n"
                    "impl Timeline {\n"
                    "    fn record(&mut self, sec: u32, seq: u8) { self.seen.insert(Stamp { sec, seq }); }\n"
                    "}\n"
                    "fn main() { let mut t = Timeline { seen: BTreeSet::new() }; t.record(2, 1); t.record(1, 9); t.record(2, 1); assert_eq!(t.seen.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeSet;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Stamp { sec: u32, seq: u8 }\n"
                    "struct Timeline { seen: BTreeSet<Stamp> }\n"
                    "impl Timeline {\n"
                    "    fn record(&mut self, sec: u32, seq: u8) { self.seen.insert(Stamp { sec, seq }); }\n"
                    "}\n"
                    "fn main() { let mut t = Timeline { seen: BTreeSet::new() }; t.record(2, 1); t.record(1, 9); t.record(2, 1); assert_eq!(t.seen.len(), 2); }\n"
                ),
            },
            {
                "id": "v9_c2_f05_btree_ord_d3",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct Bucket { tier: u8 }\n"
                    "fn sum_ordered(pairs: &[(u8, i32)]) -> Vec<i32> {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(t, v) in pairs { *m.entry(Bucket { tier: t }).or_insert(0) += v; }\n"
                    "    m.into_values().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_ordered(&[(2, 5), (1, 3), (2, 4)]), vec![3, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct Bucket { tier: u8 }\n"
                    "fn sum_ordered(pairs: &[(u8, i32)]) -> Vec<i32> {\n"
                    "    let mut m = BTreeMap::new();\n"
                    "    for &(t, v) in pairs { *m.entry(Bucket { tier: t }).or_insert(0) += v; }\n"
                    "    m.into_values().collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(sum_ordered(&[(2, 5), (1, 3), (2, 4)]), vec![3, 9]); }\n"
                ),
            },
            # --- Family 2.2: hashmap_hash_derive ---
            {
                "id": "v9_c2_f06_hashmap_hash_d1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct UserId(u32);\n"
                    "fn lookup_role(id: u32) -> &'static str {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(UserId(7), \"admin\");\n"
                    "    m.get(&UserId(id)).copied().unwrap_or(\"guest\")\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_role(7), \"admin\"); assert_eq!(lookup_role(2), \"guest\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct UserId(u32);\n"
                    "fn lookup_role(id: u32) -> &'static str {\n"
                    "    let mut m = HashMap::new();\n"
                    "    m.insert(UserId(7), \"admin\");\n"
                    "    m.get(&UserId(id)).copied().unwrap_or(\"guest\")\n"
                    "}\n"
                    "fn main() { assert_eq!(lookup_role(7), \"admin\"); assert_eq!(lookup_role(2), \"guest\"); }\n"
                ),
            },
            {
                "id": "v9_c2_f06_hashmap_hash_d2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashSet;\n"
                    "struct GridCell { r: i32, c: i32 }\n"
                    "struct Visited { set: HashSet<GridCell> }\n"
                    "impl Visited {\n"
                    "    fn mark(&mut self, r: i32, c: i32) { self.set.insert(GridCell { r, c }); }\n"
                    "}\n"
                    "fn main() { let mut v = Visited { set: HashSet::new() }; v.mark(1, 2); v.mark(1, 2); v.mark(3, 4); assert_eq!(v.set.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashSet;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct GridCell { r: i32, c: i32 }\n"
                    "struct Visited { set: HashSet<GridCell> }\n"
                    "impl Visited {\n"
                    "    fn mark(&mut self, r: i32, c: i32) { self.set.insert(GridCell { r, c }); }\n"
                    "}\n"
                    "fn main() { let mut v = Visited { set: HashSet::new() }; v.mark(1, 2); v.mark(1, 2); v.mark(3, 4); assert_eq!(v.set.len(), 2); }\n"
                ),
            },
            {
                "id": "v9_c2_f06_hashmap_hash_d3",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Edge(u16, u16);\n"
                    "fn count_edges(es: &[(u16, u16)], min_hits: usize) -> usize {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(a, b) in es { *m.entry(Edge(a, b)).or_insert(0usize) += 1; }\n"
                    "    m.values().filter(|&&c| c >= min_hits).count()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_edges(&[(1, 2), (1, 2), (2, 3)], 2), 1); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct Edge(u16, u16);\n"
                    "fn count_edges(es: &[(u16, u16)], min_hits: usize) -> usize {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(a, b) in es { *m.entry(Edge(a, b)).or_insert(0usize) += 1; }\n"
                    "    m.values().filter(|&&c| c >= min_hits).count()\n"
                    "}\n"
                    "fn main() { assert_eq!(count_edges(&[(1, 2), (1, 2), (2, 3)], 2), 1); }\n"
                ),
            },
            # --- Family 2.3: hashmap_entry_deref ---
            {
                "id": "v9_c2_f07_entry_deref_d1",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn tally_chars(s: &str, target: char) -> u32 {\n"
                    "    let mut counts = HashMap::new();\n"
                    "    for ch in s.chars() { counts.entry(ch).or_insert(0u32) += 1; }\n"
                    "    *counts.get(&target).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(tally_chars(\"ababa\", 'a'), 3); assert_eq!(tally_chars(\"ababa\", 'z'), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn tally_chars(s: &str, target: char) -> u32 {\n"
                    "    let mut counts = HashMap::new();\n"
                    "    for ch in s.chars() { *counts.entry(ch).or_insert(0u32) += 1; }\n"
                    "    *counts.get(&target).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(tally_chars(\"ababa\", 'a'), 3); assert_eq!(tally_chars(\"ababa\", 'z'), 0); }\n"
                ),
            },
            {
                "id": "v9_c2_f07_entry_deref_d2",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Bank { bal: HashMap<&'static str, i32> }\n"
                    "impl Bank {\n"
                    "    fn deposit(&mut self, who: &'static str, amt: i32) {\n"
                    "        self.bal.entry(who).or_insert(0) += amt;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Bank { bal: HashMap::new() }; b.deposit(\"al\", 50); b.deposit(\"al\", 25); assert_eq!(b.bal[\"al\"], 75); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct Bank { bal: HashMap<&'static str, i32> }\n"
                    "impl Bank {\n"
                    "    fn deposit(&mut self, who: &'static str, amt: i32) {\n"
                    "        *self.bal.entry(who).or_insert(0) += amt;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Bank { bal: HashMap::new() }; b.deposit(\"al\", 50); b.deposit(\"al\", 25); assert_eq!(b.bal[\"al\"], 75); }\n"
                ),
            },
            {
                "id": "v9_c2_f07_entry_deref_d3",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "fn hist_mod(nums: &[i32]) -> HashMap<i32, i32> {\n"
                    "    let mut h = HashMap::new();\n"
                    "    for &n in nums { h.entry(n % 3).or_insert(0) += n; }\n"
                    "    h\n"
                    "}\n"
                    "fn main() { let h = hist_mod(&[3, 4, 6, 7]); assert_eq!(h[&0], 9); assert_eq!(h[&1], 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "fn hist_mod(nums: &[i32]) -> HashMap<i32, i32> {\n"
                    "    let mut h = HashMap::new();\n"
                    "    for &n in nums { *h.entry(n % 3).or_insert(0) += n; }\n"
                    "    h\n"
                    "}\n"
                    "fn main() { let h = hist_mod(&[3, 4, 6, 7]); assert_eq!(h[&0], 9); assert_eq!(h[&1], 11); }\n"
                ),
            },
            # --- Family 2.4: dyn_trait_sized_bound ---
            {
                "id": "v9_c2_f08_dyn_sized_d1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Metric {\n"
                    "    fn fresh() -> Self;\n"
                    "    fn score(&self) -> i32;\n"
                    "}\n"
                    "struct Ping(i32);\n"
                    "impl Metric for Ping {\n"
                    "    fn fresh() -> Self { Ping(0) }\n"
                    "    fn score(&self) -> i32 { self.0 }\n"
                    "}\n"
                    "fn read_metric(m: &dyn Metric) -> i32 { m.score() }\n"
                    "fn main() { let p = Ping(12); assert_eq!(read_metric(&p), 12); }\n"
                ),
                "_oracle_gold": (
                    "trait Metric {\n"
                    "    fn fresh() -> Self where Self: Sized;\n"
                    "    fn score(&self) -> i32;\n"
                    "}\n"
                    "struct Ping(i32);\n"
                    "impl Metric for Ping {\n"
                    "    fn fresh() -> Self { Ping(0) }\n"
                    "    fn score(&self) -> i32 { self.0 }\n"
                    "}\n"
                    "fn read_metric(m: &dyn Metric) -> i32 { m.score() }\n"
                    "fn main() { let p = Ping(12); assert_eq!(read_metric(&p), 12); }\n"
                ),
            },
            {
                "id": "v9_c2_f08_dyn_sized_d2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Filter {\n"
                    "    fn default_filter() -> Self;\n"
                    "    fn accepts(&self, x: i32) -> bool;\n"
                    "}\n"
                    "struct Above(i32);\n"
                    "impl Filter for Above {\n"
                    "    fn default_filter() -> Self { Above(0) }\n"
                    "    fn accepts(&self, x: i32) -> bool { x > self.0 }\n"
                    "}\n"
                    "struct Pipeline { f: Box<dyn Filter> }\n"
                    "impl Pipeline { fn run(&self, x: i32) -> bool { self.f.accepts(x) } }\n"
                    "fn main() { let p = Pipeline { f: Box::new(Above(5)) }; assert!(p.run(8)); assert!(!p.run(3)); }\n"
                ),
                "_oracle_gold": (
                    "trait Filter {\n"
                    "    fn default_filter() -> Self where Self: Sized;\n"
                    "    fn accepts(&self, x: i32) -> bool;\n"
                    "}\n"
                    "struct Above(i32);\n"
                    "impl Filter for Above {\n"
                    "    fn default_filter() -> Self { Above(0) }\n"
                    "    fn accepts(&self, x: i32) -> bool { x > self.0 }\n"
                    "}\n"
                    "struct Pipeline { f: Box<dyn Filter> }\n"
                    "impl Pipeline { fn run(&self, x: i32) -> bool { self.f.accepts(x) } }\n"
                    "fn main() { let p = Pipeline { f: Box::new(Above(5)) }; assert!(p.run(8)); assert!(!p.run(3)); }\n"
                ),
            },
            {
                "id": "v9_c2_f08_dyn_sized_d3",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Op {\n"
                    "    fn identity() -> Self;\n"
                    "    fn eval(&self, v: i32) -> i32;\n"
                    "}\n"
                    "struct Scale(i32);\n"
                    "impl Op for Scale {\n"
                    "    fn identity() -> Self { Scale(1) }\n"
                    "    fn eval(&self, v: i32) -> i32 { v * self.0 }\n"
                    "}\n"
                    "fn apply_all(ops: &[&dyn Op], init: i32) -> i32 {\n"
                    "    let mut cur = init;\n"
                    "    for op in ops { cur = op.eval(cur); }\n"
                    "    cur\n"
                    "}\n"
                    "fn main() { let a = Scale(2); let b = Scale(3); assert_eq!(apply_all(&[&a, &b], 5), 30); }\n"
                ),
                "_oracle_gold": (
                    "trait Op {\n"
                    "    fn identity() -> Self where Self: Sized;\n"
                    "    fn eval(&self, v: i32) -> i32;\n"
                    "}\n"
                    "struct Scale(i32);\n"
                    "impl Op for Scale {\n"
                    "    fn identity() -> Self { Scale(1) }\n"
                    "    fn eval(&self, v: i32) -> i32 { v * self.0 }\n"
                    "}\n"
                    "fn apply_all(ops: &[&dyn Op], init: i32) -> i32 {\n"
                    "    let mut cur = init;\n"
                    "    for op in ops { cur = op.eval(cur); }\n"
                    "    cur\n"
                    "}\n"
                    "fn main() { let a = Scale(2); let b = Scale(3); assert_eq!(apply_all(&[&a, &b], 5), 30); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v9_c2_f05_btree_ord_gv",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct JobId { prio: u8, num: u16 }\n"
                    "fn first_job(xs: &[(u8, u16, &'static str)]) -> &'static str {\n"
                    "    let mut q = BTreeMap::new();\n"
                    "    for &(p, n, name) in xs { q.insert(JobId { prio: p, num: n }, name); }\n"
                    "    *q.values().next().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_job(&[(2, 1, \"late\"), (1, 5, \"early\")]), \"early\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct JobId { prio: u8, num: u16 }\n"
                    "fn first_job(xs: &[(u8, u16, &'static str)]) -> &'static str {\n"
                    "    let mut q = BTreeMap::new();\n"
                    "    for &(p, n, name) in xs { q.insert(JobId { prio: p, num: n }, name); }\n"
                    "    *q.values().next().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(first_job(&[(2, 1, \"late\"), (1, 5, \"early\")]), \"early\"); }\n"
                ),
            },
            {
                "id": "v9_c2_f06_hashmap_hash_gv",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Zone { x: i16, y: i16 }\n"
                    "fn zone_score(zs: &[(i16, i16, i32)], qx: i16, qy: i16) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(x, y, s) in zs { m.insert(Zone { x, y }, s); }\n"
                    "    *m.get(&Zone { x: qx, y: qy }).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(zone_score(&[(1, 2, 99)], 1, 2), 99); assert_eq!(zone_score(&[(1, 2, 99)], 0, 0), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct Zone { x: i16, y: i16 }\n"
                    "fn zone_score(zs: &[(i16, i16, i32)], qx: i16, qy: i16) -> i32 {\n"
                    "    let mut m = HashMap::new();\n"
                    "    for &(x, y, s) in zs { m.insert(Zone { x, y }, s); }\n"
                    "    *m.get(&Zone { x: qx, y: qy }).unwrap_or(&0)\n"
                    "}\n"
                    "fn main() { assert_eq!(zone_score(&[(1, 2, 99)], 1, 2), 99); assert_eq!(zone_score(&[(1, 2, 99)], 0, 0), 0); }\n"
                ),
            },
            {
                "id": "v9_c2_f07_entry_deref_gv",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Ledger { sums: HashMap<u8, i32> }\n"
                    "impl Ledger {\n"
                    "    fn add_line(&mut self, cat: u8, val: i32) {\n"
                    "        self.sums.entry(cat).or_insert(0) += val;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = Ledger { sums: HashMap::new() }; l.add_line(1, 10); l.add_line(1, 15); assert_eq!(l.sums[&1], 25); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct Ledger { sums: HashMap<u8, i32> }\n"
                    "impl Ledger {\n"
                    "    fn add_line(&mut self, cat: u8, val: i32) {\n"
                    "        *self.sums.entry(cat).or_insert(0) += val;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = Ledger { sums: HashMap::new() }; l.add_line(1, 10); l.add_line(1, 15); assert_eq!(l.sums[&1], 25); }\n"
                ),
            },
            {
                "id": "v9_c2_f08_dyn_sized_gv",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Checker {\n"
                    "    fn baseline() -> Self;\n"
                    "    fn ok(&self, v: i32) -> bool;\n"
                    "}\n"
                    "struct NonNeg;\n"
                    "impl Checker for NonNeg {\n"
                    "    fn baseline() -> Self { NonNeg }\n"
                    "    fn ok(&self, v: i32) -> bool { v >= 0 }\n"
                    "}\n"
                    "fn verify_one(c: &dyn Checker, v: i32) -> bool { c.ok(v) }\n"
                    "fn main() { assert!(verify_one(&NonNeg, 4)); assert!(!verify_one(&NonNeg, -2)); }\n"
                ),
                "_oracle_gold": (
                    "trait Checker {\n"
                    "    fn baseline() -> Self where Self: Sized;\n"
                    "    fn ok(&self, v: i32) -> bool;\n"
                    "}\n"
                    "struct NonNeg;\n"
                    "impl Checker for NonNeg {\n"
                    "    fn baseline() -> Self { NonNeg }\n"
                    "    fn ok(&self, v: i32) -> bool { v >= 0 }\n"
                    "}\n"
                    "fn verify_one(c: &dyn Checker, v: i32) -> bool { c.ok(v) }\n"
                    "fn main() { assert!(verify_one(&NonNeg, 4)); assert!(!verify_one(&NonNeg, -2)); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v9_c2_f05_btree_ord_t1",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq)]\n"
                    "struct EpochKey { epoch: u16, slot: u8 }\n"
                    "struct Index { table: BTreeMap<EpochKey, i32> }\n"
                    "impl Index {\n"
                    "    fn new() -> Self { Self { table: BTreeMap::new() } }\n"
                    "    fn put(&mut self, epoch: u16, slot: u8, val: i32) { self.table.insert(EpochKey { epoch, slot }, val); }\n"
                    "    fn first_val(&self) -> i32 { *self.table.values().next().unwrap() }\n"
                    "}\n"
                    "fn main() { let mut ix = Index::new(); ix.put(2, 0, 200); ix.put(1, 3, 103); assert_eq!(ix.first_val(), 103); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "#[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "struct EpochKey { epoch: u16, slot: u8 }\n"
                    "struct Index { table: BTreeMap<EpochKey, i32> }\n"
                    "impl Index {\n"
                    "    fn new() -> Self { Self { table: BTreeMap::new() } }\n"
                    "    fn put(&mut self, epoch: u16, slot: u8, val: i32) { self.table.insert(EpochKey { epoch, slot }, val); }\n"
                    "    fn first_val(&self) -> i32 { *self.table.values().next().unwrap() }\n"
                    "}\n"
                    "fn main() { let mut ix = Index::new(); ix.put(2, 0, 200); ix.put(1, 3, 103); assert_eq!(ix.first_val(), 103); }\n"
                ),
            },
            {
                "id": "v9_c2_f05_btree_ord_t2",
                "family": "btreemap_ord_derive",
                "buggy": (
                    "mod sched {\n"
                    "    use std::collections::BTreeSet;\n"
                    "    #[derive(PartialEq, Eq)]\n"
                    "    struct Ticket(u32);\n"
                    "    pub fn min_ticket(ids: &[u32]) -> u32 {\n"
                    "        let mut s = BTreeSet::new();\n"
                    "        for &id in ids { s.insert(Ticket(id)); }\n"
                    "        s.iter().next().unwrap().0\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(sched::min_ticket(&[9, 4, 7]), 4); }\n"
                ),
                "_oracle_gold": (
                    "mod sched {\n"
                    "    use std::collections::BTreeSet;\n"
                    "    #[derive(PartialEq, Eq, PartialOrd, Ord)]\n"
                    "    struct Ticket(u32);\n"
                    "    pub fn min_ticket(ids: &[u32]) -> u32 {\n"
                    "        let mut s = BTreeSet::new();\n"
                    "        for &id in ids { s.insert(Ticket(id)); }\n"
                    "        s.iter().next().unwrap().0\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(sched::min_ticket(&[9, 4, 7]), 4); }\n"
                ),
            },
            {
                "id": "v9_c2_f06_hashmap_hash_t1",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Tile { col: i32, row: i32 }\n"
                    "struct Board { cells: HashMap<Tile, u8> }\n"
                    "impl Board {\n"
                    "    fn new() -> Self { Self { cells: HashMap::new() } }\n"
                    "    fn set(&mut self, col: i32, row: i32, v: u8) { self.cells.insert(Tile { col, row }, v); }\n"
                    "    fn get(&self, col: i32, row: i32) -> u8 { *self.cells.get(&Tile { col, row }).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut b = Board::new(); b.set(2, 5, 9); assert_eq!(b.get(2, 5), 9); assert_eq!(b.get(0, 0), 0); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "#[derive(Hash, Eq, PartialEq)]\n"
                    "struct Tile { col: i32, row: i32 }\n"
                    "struct Board { cells: HashMap<Tile, u8> }\n"
                    "impl Board {\n"
                    "    fn new() -> Self { Self { cells: HashMap::new() } }\n"
                    "    fn set(&mut self, col: i32, row: i32, v: u8) { self.cells.insert(Tile { col, row }, v); }\n"
                    "    fn get(&self, col: i32, row: i32) -> u8 { *self.cells.get(&Tile { col, row }).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut b = Board::new(); b.set(2, 5, 9); assert_eq!(b.get(2, 5), 9); assert_eq!(b.get(0, 0), 0); }\n"
                ),
            },
            {
                "id": "v9_c2_f06_hashmap_hash_t2",
                "family": "hashmap_hash_derive",
                "buggy": (
                    "mod dedup {\n"
                    "    use std::collections::HashSet;\n"
                    "    struct Tag(u8, u8);\n"
                    "    pub fn unique_pairs(ps: &[(u8, u8)]) -> usize {\n"
                    "        let mut seen = HashSet::new();\n"
                    "        for &(a, b) in ps { seen.insert(Tag(a, b)); }\n"
                    "        seen.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(dedup::unique_pairs(&[(1, 3), (2, 4), (1, 3)]), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod dedup {\n"
                    "    use std::collections::HashSet;\n"
                    "    #[derive(Hash, Eq, PartialEq)]\n"
                    "    struct Tag(u8, u8);\n"
                    "    pub fn unique_pairs(ps: &[(u8, u8)]) -> usize {\n"
                    "        let mut seen = HashSet::new();\n"
                    "        for &(a, b) in ps { seen.insert(Tag(a, b)); }\n"
                    "        seen.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(dedup::unique_pairs(&[(1, 3), (2, 4), (1, 3)]), 2); }\n"
                ),
            },
            {
                "id": "v9_c2_f07_entry_deref_t1",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "use std::collections::HashMap;\n"
                    "struct Inventory { stock: HashMap<&'static str, u32> }\n"
                    "impl Inventory {\n"
                    "    fn new() -> Self { Self { stock: HashMap::new() } }\n"
                    "    fn restock(&mut self, sku: &'static str, qty: u32) {\n"
                    "        self.stock.entry(sku).or_insert(0) += qty;\n"
                    "    }\n"
                    "    fn qty(&self, sku: &str) -> u32 { *self.stock.get(sku).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut inv = Inventory::new(); inv.restock(\"bolt\", 12); inv.restock(\"bolt\", 8); assert_eq!(inv.qty(\"bolt\"), 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::HashMap;\n"
                    "struct Inventory { stock: HashMap<&'static str, u32> }\n"
                    "impl Inventory {\n"
                    "    fn new() -> Self { Self { stock: HashMap::new() } }\n"
                    "    fn restock(&mut self, sku: &'static str, qty: u32) {\n"
                    "        *self.stock.entry(sku).or_insert(0) += qty;\n"
                    "    }\n"
                    "    fn qty(&self, sku: &str) -> u32 { *self.stock.get(sku).unwrap_or(&0) }\n"
                    "}\n"
                    "fn main() { let mut inv = Inventory::new(); inv.restock(\"bolt\", 12); inv.restock(\"bolt\", 8); assert_eq!(inv.qty(\"bolt\"), 20); }\n"
                ),
            },
            {
                "id": "v9_c2_f07_entry_deref_t2",
                "family": "hashmap_entry_deref",
                "buggy": (
                    "mod votes {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub fn top_count(ballots: &[u8]) -> u32 {\n"
                    "        let mut m = HashMap::new();\n"
                    "        for &b in ballots { m.entry(b).or_insert(0u32) += 1; }\n"
                    "        *m.values().max().unwrap_or(&0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(votes::top_count(&[2, 1, 2, 3, 2]), 3); }\n"
                ),
                "_oracle_gold": (
                    "mod votes {\n"
                    "    use std::collections::HashMap;\n"
                    "    pub fn top_count(ballots: &[u8]) -> u32 {\n"
                    "        let mut m = HashMap::new();\n"
                    "        for &b in ballots { *m.entry(b).or_insert(0u32) += 1; }\n"
                    "        *m.values().max().unwrap_or(&0)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(votes::top_count(&[2, 1, 2, 3, 2]), 3); }\n"
                ),
            },
            {
                "id": "v9_c2_f08_dyn_sized_t1",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "trait Pricing {\n"
                    "    fn standard() -> Self;\n"
                    "    fn cost(&self, units: i32) -> i32;\n"
                    "}\n"
                    "struct Flat(i32);\n"
                    "impl Pricing for Flat {\n"
                    "    fn standard() -> Self { Flat(10) }\n"
                    "    fn cost(&self, units: i32) -> i32 { self.0 * units }\n"
                    "}\n"
                    "struct Engine { plan: Box<dyn Pricing> }\n"
                    "impl Engine {\n"
                    "    fn new(plan: Box<dyn Pricing>) -> Self { Self { plan } }\n"
                    "    fn bill(&self, u: i32) -> i32 { self.plan.cost(u) }\n"
                    "}\n"
                    "fn main() { let e = Engine::new(Box::new(Flat(7))); assert_eq!(e.bill(4), 28); }\n"
                ),
                "_oracle_gold": (
                    "trait Pricing {\n"
                    "    fn standard() -> Self where Self: Sized;\n"
                    "    fn cost(&self, units: i32) -> i32;\n"
                    "}\n"
                    "struct Flat(i32);\n"
                    "impl Pricing for Flat {\n"
                    "    fn standard() -> Self { Flat(10) }\n"
                    "    fn cost(&self, units: i32) -> i32 { self.0 * units }\n"
                    "}\n"
                    "struct Engine { plan: Box<dyn Pricing> }\n"
                    "impl Engine {\n"
                    "    fn new(plan: Box<dyn Pricing>) -> Self { Self { plan } }\n"
                    "    fn bill(&self, u: i32) -> i32 { self.plan.cost(u) }\n"
                    "}\n"
                    "fn main() { let e = Engine::new(Box::new(Flat(7))); assert_eq!(e.bill(4), 28); }\n"
                ),
            },
            {
                "id": "v9_c2_f08_dyn_sized_t2",
                "family": "dyn_trait_sized_bound",
                "buggy": (
                    "mod hooks {\n"
                    "    pub trait Rule {\n"
                    "        fn empty() -> Self;\n"
                    "        fn bonus(&self, x: i32) -> i32;\n"
                    "    }\n"
                    "    pub struct Add(pub i32);\n"
                    "    impl Rule for Add {\n"
                    "        fn empty() -> Self { Add(0) }\n"
                    "        fn bonus(&self, x: i32) -> i32 { x + self.0 }\n"
                    "    }\n"
                    "    pub fn run_rule(r: &dyn Rule, x: i32) -> i32 { r.bonus(x) }\n"
                    "}\n"
                    "fn main() { assert_eq!(hooks::run_rule(&hooks::Add(9), 6), 15); }\n"
                ),
                "_oracle_gold": (
                    "mod hooks {\n"
                    "    pub trait Rule {\n"
                    "        fn empty() -> Self where Self: Sized;\n"
                    "        fn bonus(&self, x: i32) -> i32;\n"
                    "    }\n"
                    "    pub struct Add(pub i32);\n"
                    "    impl Rule for Add {\n"
                    "        fn empty() -> Self { Add(0) }\n"
                    "        fn bonus(&self, x: i32) -> i32 { x + self.0 }\n"
                    "    }\n"
                    "    pub fn run_rule(r: &dyn Rule, x: i32) -> i32 { r.bonus(x) }\n"
                    "}\n"
                    "fn main() { assert_eq!(hooks::run_rule(&hooks::Add(9), 6), 15); }\n"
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
                "id": "v9_c3_f09_mutex_d1",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn add_sync(m: &Mutex<i32>, delta: i32) -> i32 {\n"
                    "    *m += delta;\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(10); assert_eq!(add_sync(&m, 5), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn add_sync(m: &Mutex<i32>, delta: i32) -> i32 {\n"
                    "    *m.lock().unwrap() += delta;\n"
                    "    *m.lock().unwrap()\n"
                    "}\n"
                    "fn main() { let m = Mutex::new(10); assert_eq!(add_sync(&m, 5), 15); }\n"
                ),
            },
            {
                "id": "v9_c3_f09_mutex_d2",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct EventBuf { items: Mutex<Vec<i32>>, tag: u8 }\n"
                    "impl EventBuf {\n"
                    "    fn emit(&self, v: i32) { self.items.push(v); }\n"
                    "}\n"
                    "fn main() { let e = EventBuf { items: Mutex::new(Vec::new()), tag: 1 }; e.emit(4); e.emit(7); assert_eq!(&*e.items.lock().unwrap(), &[4, 7]); assert_eq!(e.tag, 1); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct EventBuf { items: Mutex<Vec<i32>>, tag: u8 }\n"
                    "impl EventBuf {\n"
                    "    fn emit(&self, v: i32) { self.items.lock().unwrap().push(v); }\n"
                    "}\n"
                    "fn main() { let e = EventBuf { items: Mutex::new(Vec::new()), tag: 1 }; e.emit(4); e.emit(7); assert_eq!(&*e.items.lock().unwrap(), &[4, 7]); assert_eq!(e.tag, 1); }\n"
                ),
            },
            {
                "id": "v9_c3_f09_mutex_d3",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "fn sum_odds(xs: &[i32], out: &Mutex<i32>) {\n"
                    "    for &x in xs { if x % 2 != 0 { *out += x; } }\n"
                    "}\n"
                    "fn main() { let o = Mutex::new(0); sum_odds(&[1, 2, 5, 6], &o); assert_eq!(*o.lock().unwrap(), 6); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "fn sum_odds(xs: &[i32], out: &Mutex<i32>) {\n"
                    "    for &x in xs { if x % 2 != 0 { *out.lock().unwrap() += x; } }\n"
                    "}\n"
                    "fn main() { let o = Mutex::new(0); sum_odds(&[1, 2, 5, 6], &o); assert_eq!(*o.lock().unwrap(), 6); }\n"
                ),
            },
            # --- Family 3.2: rwlock_write_guard ---
            {
                "id": "v9_c3_f10_rwlock_w_d1",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn bump_rw(lk: &RwLock<i32>, k: i32) {\n"
                    "    *lk += k;\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(3); bump_rw(&r, 9); assert_eq!(*r.read().unwrap(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn bump_rw(lk: &RwLock<i32>, k: i32) {\n"
                    "    *lk.write().unwrap() += k;\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(3); bump_rw(&r, 9); assert_eq!(*r.read().unwrap(), 12); }\n"
                ),
            },
            {
                "id": "v9_c3_f10_rwlock_w_d2",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Journal { lines: RwLock<Vec<String>>, ver: u16 }\n"
                    "impl Journal {\n"
                    "    fn append(&self, s: &str) { self.lines.push(s.to_string()); }\n"
                    "}\n"
                    "fn main() { let j = Journal { lines: RwLock::new(Vec::new()), ver: 4 }; j.append(\"a\"); assert_eq!(j.lines.read().unwrap().len(), 1); assert_eq!(j.ver, 4); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Journal { lines: RwLock<Vec<String>>, ver: u16 }\n"
                    "impl Journal {\n"
                    "    fn append(&self, s: &str) { self.lines.write().unwrap().push(s.to_string()); }\n"
                    "}\n"
                    "fn main() { let j = Journal { lines: RwLock::new(Vec::new()), ver: 4 }; j.append(\"a\"); assert_eq!(j.lines.read().unwrap().len(), 1); assert_eq!(j.ver, 4); }\n"
                ),
            },
            {
                "id": "v9_c3_f10_rwlock_w_d3",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn add_high(vals: &[i32], acc: &RwLock<i32>) {\n"
                    "    for &v in vals { if v >= 10 { *acc += v; } }\n"
                    "}\n"
                    "fn main() { let a = RwLock::new(0); add_high(&[3, 12, 20], &a); assert_eq!(*a.read().unwrap(), 32); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn add_high(vals: &[i32], acc: &RwLock<i32>) {\n"
                    "    for &v in vals { if v >= 10 { *acc.write().unwrap() += v; } }\n"
                    "}\n"
                    "fn main() { let a = RwLock::new(0); add_high(&[3, 12, 20], &a); assert_eq!(*a.read().unwrap(), 32); }\n"
                ),
            },
            # --- Family 3.3: rwlock_read_guard ---
            {
                "id": "v9_c3_f11_rwlock_r_d1",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn read_len(shared: &RwLock<Vec<i32>>) -> usize {\n"
                    "    shared.len()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 2, 3, 4]); assert_eq!(read_len(&r), 4); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn read_len(shared: &RwLock<Vec<i32>>) -> usize {\n"
                    "    shared.read().unwrap().len()\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(vec![1, 2, 3, 4]); assert_eq!(read_len(&r), 4); }\n"
                ),
            },
            {
                "id": "v9_c3_f11_rwlock_r_d2",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Config { host: RwLock<String>, port: u16 }\n"
                    "impl Config {\n"
                    "    fn host_bytes(&self) -> usize { self.host.len() }\n"
                    "}\n"
                    "fn main() { let c = Config { host: RwLock::new(String::from(\"local\")), port: 80 }; assert_eq!(c.host_bytes(), 5); assert_eq!(c.port, 80); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Config { host: RwLock<String>, port: u16 }\n"
                    "impl Config {\n"
                    "    fn host_bytes(&self) -> usize { self.host.read().unwrap().len() }\n"
                    "}\n"
                    "fn main() { let c = Config { host: RwLock::new(String::from(\"local\")), port: 80 }; assert_eq!(c.host_bytes(), 5); assert_eq!(c.port, 80); }\n"
                ),
            },
            {
                "id": "v9_c3_f11_rwlock_r_d3",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "fn check_threshold(val: &RwLock<i32>, lim: i32) -> bool {\n"
                    "    *val >= lim\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(18); assert!(check_threshold(&r, 10)); assert!(!check_threshold(&r, 25)); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "fn check_threshold(val: &RwLock<i32>, lim: i32) -> bool {\n"
                    "    *val.read().unwrap() >= lim\n"
                    "}\n"
                    "fn main() { let r = RwLock::new(18); assert!(check_threshold(&r, 10)); assert!(!check_threshold(&r, 25)); }\n"
                ),
            },
            # --- Family 3.4: atomic_fetch_add ---
            {
                "id": "v9_c3_f12_atomic_add_d1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn inc_atomic(c: &AtomicUsize, n: usize) {\n"
                    "    *c += n;\n"
                    "}\n"
                    "fn main() { let a = AtomicUsize::new(4); inc_atomic(&a, 6); assert_eq!(a.load(Ordering::SeqCst), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn inc_atomic(c: &AtomicUsize, n: usize) {\n"
                    "    c.fetch_add(n, Ordering::SeqCst);\n"
                    "}\n"
                    "fn main() { let a = AtomicUsize::new(4); inc_atomic(&a, 6); assert_eq!(a.load(Ordering::SeqCst), 10); }\n"
                ),
            },
            {
                "id": "v9_c3_f12_atomic_add_d2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "struct Stats { bytes: AtomicI32, active: bool }\n"
                    "impl Stats {\n"
                    "    fn record(&self, n: i32) {\n"
                    "        if self.active { *self.bytes += n; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Stats { bytes: AtomicI32::new(10), active: true }; s.record(15); assert_eq!(s.bytes.load(Ordering::SeqCst), 25); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "struct Stats { bytes: AtomicI32, active: bool }\n"
                    "impl Stats {\n"
                    "    fn record(&self, n: i32) {\n"
                    "        if self.active { self.bytes.fetch_add(n, Ordering::SeqCst); }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = Stats { bytes: AtomicI32::new(10), active: true }; s.record(15); assert_eq!(s.bytes.load(Ordering::SeqCst), 25); }\n"
                ),
            },
            {
                "id": "v9_c3_f12_atomic_add_d3",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn count_nonzero(xs: &[i32], hits: &AtomicUsize) {\n"
                    "    for &x in xs { if x != 0 { *hits += 1; } }\n"
                    "}\n"
                    "fn main() { let h = AtomicUsize::new(0); count_nonzero(&[0, 5, 0, 9, 2], &h); assert_eq!(h.load(Ordering::SeqCst), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "fn count_nonzero(xs: &[i32], hits: &AtomicUsize) {\n"
                    "    for &x in xs { if x != 0 { hits.fetch_add(1, Ordering::SeqCst); } }\n"
                    "}\n"
                    "fn main() { let h = AtomicUsize::new(0); count_nonzero(&[0, 5, 0, 9, 2], &h); assert_eq!(h.load(Ordering::SeqCst), 3); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v9_c3_f09_mutex_gv",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct Accum { sum: Mutex<i32>, scale: i32 }\n"
                    "impl Accum {\n"
                    "    fn push(&self, x: i32) { *self.sum += x * self.scale; }\n"
                    "}\n"
                    "fn main() { let a = Accum { sum: Mutex::new(2), scale: 3 }; a.push(4); assert_eq!(*a.sum.lock().unwrap(), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct Accum { sum: Mutex<i32>, scale: i32 }\n"
                    "impl Accum {\n"
                    "    fn push(&self, x: i32) { *self.sum.lock().unwrap() += x * self.scale; }\n"
                    "}\n"
                    "fn main() { let a = Accum { sum: Mutex::new(2), scale: 3 }; a.push(4); assert_eq!(*a.sum.lock().unwrap(), 14); }\n"
                ),
            },
            {
                "id": "v9_c3_f10_rwlock_w_gv",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Pool { total: RwLock<i32>, bias: i32 }\n"
                    "impl Pool {\n"
                    "    fn add_one(&self, v: i32) { *self.total += v + self.bias; }\n"
                    "}\n"
                    "fn main() { let p = Pool { total: RwLock::new(1), bias: 2 }; p.add_one(7); assert_eq!(*p.total.read().unwrap(), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Pool { total: RwLock<i32>, bias: i32 }\n"
                    "impl Pool {\n"
                    "    fn add_one(&self, v: i32) { *self.total.write().unwrap() += v + self.bias; }\n"
                    "}\n"
                    "fn main() { let p = Pool { total: RwLock::new(1), bias: 2 }; p.add_one(7); assert_eq!(*p.total.read().unwrap(), 10); }\n"
                ),
            },
            {
                "id": "v9_c3_f11_rwlock_r_gv",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Catalog { tags: RwLock<Vec<&'static str>>, open: bool }\n"
                    "impl Catalog {\n"
                    "    fn count(&self) -> usize { if self.open { self.tags.len() } else { 0 } }\n"
                    "}\n"
                    "fn main() { let c = Catalog { tags: RwLock::new(vec![\"x\", \"y\"]), open: true }; assert_eq!(c.count(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Catalog { tags: RwLock<Vec<&'static str>>, open: bool }\n"
                    "impl Catalog {\n"
                    "    fn count(&self) -> usize { if self.open { self.tags.read().unwrap().len() } else { 0 } }\n"
                    "}\n"
                    "fn main() { let c = Catalog { tags: RwLock::new(vec![\"x\", \"y\"]), open: true }; assert_eq!(c.count(), 2); }\n"
                ),
            },
            {
                "id": "v9_c3_f12_atomic_add_gv",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct Traffic { reqs: AtomicUsize, weight: usize }\n"
                    "impl Traffic {\n"
                    "    fn hit(&self) { *self.reqs += self.weight; }\n"
                    "}\n"
                    "fn main() { let t = Traffic { reqs: AtomicUsize::new(2), weight: 5 }; t.hit(); assert_eq!(t.reqs.load(Ordering::SeqCst), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "struct Traffic { reqs: AtomicUsize, weight: usize }\n"
                    "impl Traffic {\n"
                    "    fn hit(&self) { self.reqs.fetch_add(self.weight, Ordering::SeqCst); }\n"
                    "}\n"
                    "fn main() { let t = Traffic { reqs: AtomicUsize::new(2), weight: 5 }; t.hit(); assert_eq!(t.reqs.load(Ordering::SeqCst), 7); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v9_c3_f09_mutex_t1",
                "family": "mutex_lock_guard",
                "buggy": (
                    "use std::sync::Mutex;\n"
                    "struct SafeCounter { val: Mutex<i32>, step: i32 }\n"
                    "impl SafeCounter {\n"
                    "    fn new(init: i32, step: i32) -> Self { Self { val: Mutex::new(init), step } }\n"
                    "    fn tick(&self, n: i32) {\n"
                    "        *self.val += self.step * n;\n"
                    "    }\n"
                    "    fn get(&self) -> i32 { *self.val.lock().unwrap() }\n"
                    "}\n"
                    "fn main() { let c = SafeCounter::new(5, 3); c.tick(4); assert_eq!(c.get(), 17); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::Mutex;\n"
                    "struct SafeCounter { val: Mutex<i32>, step: i32 }\n"
                    "impl SafeCounter {\n"
                    "    fn new(init: i32, step: i32) -> Self { Self { val: Mutex::new(init), step } }\n"
                    "    fn tick(&self, n: i32) {\n"
                    "        *self.val.lock().unwrap() += self.step * n;\n"
                    "    }\n"
                    "    fn get(&self) -> i32 { *self.val.lock().unwrap() }\n"
                    "}\n"
                    "fn main() { let c = SafeCounter::new(5, 3); c.tick(4); assert_eq!(c.get(), 17); }\n"
                ),
            },
            {
                "id": "v9_c3_f09_mutex_t2",
                "family": "mutex_lock_guard",
                "buggy": (
                    "mod sink {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub fn collect_gt(xs: &[i32], cut: i32, dst: &Mutex<Vec<i32>>) {\n"
                    "        for &x in xs {\n"
                    "            if x > cut { dst.push(x); }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = std::sync::Mutex::new(Vec::new()); sink::collect_gt(&[2, 9, 4, 11], 5, &d); assert_eq!(&*d.lock().unwrap(), &[9, 11]); }\n"
                ),
                "_oracle_gold": (
                    "mod sink {\n"
                    "    use std::sync::Mutex;\n"
                    "    pub fn collect_gt(xs: &[i32], cut: i32, dst: &Mutex<Vec<i32>>) {\n"
                    "        for &x in xs {\n"
                    "            if x > cut { dst.lock().unwrap().push(x); }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = std::sync::Mutex::new(Vec::new()); sink::collect_gt(&[2, 9, 4, 11], 5, &d); assert_eq!(&*d.lock().unwrap(), &[9, 11]); }\n"
                ),
            },
            {
                "id": "v9_c3_f10_rwlock_w_t1",
                "family": "rwlock_write_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct SharedLog { rows: RwLock<Vec<i32>>, mult: i32 }\n"
                    "impl SharedLog {\n"
                    "    fn new(mult: i32) -> Self { Self { rows: RwLock::new(Vec::new()), mult } }\n"
                    "    fn log(&self, v: i32) {\n"
                    "        self.rows.push(v * self.mult);\n"
                    "    }\n"
                    "    fn sum(&self) -> i32 { self.rows.read().unwrap().iter().sum() }\n"
                    "}\n"
                    "fn main() { let l = SharedLog::new(2); l.log(3); l.log(5); assert_eq!(l.sum(), 16); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct SharedLog { rows: RwLock<Vec<i32>>, mult: i32 }\n"
                    "impl SharedLog {\n"
                    "    fn new(mult: i32) -> Self { Self { rows: RwLock::new(Vec::new()), mult } }\n"
                    "    fn log(&self, v: i32) {\n"
                    "        self.rows.write().unwrap().push(v * self.mult);\n"
                    "    }\n"
                    "    fn sum(&self) -> i32 { self.rows.read().unwrap().iter().sum() }\n"
                    "}\n"
                    "fn main() { let l = SharedLog::new(2); l.log(3); l.log(5); assert_eq!(l.sum(), 16); }\n"
                ),
            },
            {
                "id": "v9_c3_f10_rwlock_w_t2",
                "family": "rwlock_write_guard",
                "buggy": (
                    "mod balancer {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub fn credit_all(amts: &[i32], bal: &RwLock<i32>) -> i32 {\n"
                    "        for &a in amts {\n"
                    "            if a > 0 { *bal += a; }\n"
                    "        }\n"
                    "        *bal.read().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = std::sync::RwLock::new(10); assert_eq!(balancer::credit_all(&[-2, 5, 7], &b), 22); }\n"
                ),
                "_oracle_gold": (
                    "mod balancer {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub fn credit_all(amts: &[i32], bal: &RwLock<i32>) -> i32 {\n"
                    "        for &a in amts {\n"
                    "            if a > 0 { *bal.write().unwrap() += a; }\n"
                    "        }\n"
                    "        *bal.read().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = std::sync::RwLock::new(10); assert_eq!(balancer::credit_all(&[-2, 5, 7], &b), 22); }\n"
                ),
            },
            {
                "id": "v9_c3_f11_rwlock_r_t1",
                "family": "rwlock_read_guard",
                "buggy": (
                    "use std::sync::RwLock;\n"
                    "struct Registry { names: RwLock<Vec<String>>, id: u8 }\n"
                    "impl Registry {\n"
                    "    fn new(id: u8, names: Vec<String>) -> Self { Self { names: RwLock::new(names), id } }\n"
                    "    fn total_chars(&self) -> usize {\n"
                    "        self.names.iter().map(|s| s.len()).sum()\n"
                    "    }\n"
                    "    fn id(&self) -> u8 { self.id }\n"
                    "}\n"
                    "fn main() { let r = Registry::new(2, vec![String::from(\"hi\"), String::from(\"rust\")]); assert_eq!(r.total_chars(), 6); assert_eq!(r.id(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::RwLock;\n"
                    "struct Registry { names: RwLock<Vec<String>>, id: u8 }\n"
                    "impl Registry {\n"
                    "    fn new(id: u8, names: Vec<String>) -> Self { Self { names: RwLock::new(names), id } }\n"
                    "    fn total_chars(&self) -> usize {\n"
                    "        self.names.read().unwrap().iter().map(|s| s.len()).sum()\n"
                    "    }\n"
                    "    fn id(&self) -> u8 { self.id }\n"
                    "}\n"
                    "fn main() { let r = Registry::new(2, vec![String::from(\"hi\"), String::from(\"rust\")]); assert_eq!(r.total_chars(), 6); assert_eq!(r.id(), 2); }\n"
                ),
            },
            {
                "id": "v9_c3_f11_rwlock_r_t2",
                "family": "rwlock_read_guard",
                "buggy": (
                    "mod monitor {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub fn scaled(metric: &RwLock<i32>, factor: i32) -> i32 {\n"
                    "        *metric * factor\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = std::sync::RwLock::new(7); assert_eq!(monitor::scaled(&m, 4), 28); }\n"
                ),
                "_oracle_gold": (
                    "mod monitor {\n"
                    "    use std::sync::RwLock;\n"
                    "    pub fn scaled(metric: &RwLock<i32>, factor: i32) -> i32 {\n"
                    "        *metric.read().unwrap() * factor\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = std::sync::RwLock::new(7); assert_eq!(monitor::scaled(&m, 4), 28); }\n"
                ),
            },
            {
                "id": "v9_c3_f12_atomic_add_t1",
                "family": "atomic_fetch_add",
                "buggy": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "struct Metrics { total: AtomicI32, factor: i32 }\n"
                    "impl Metrics {\n"
                    "    fn new(init: i32, factor: i32) -> Self { Self { total: AtomicI32::new(init), factor } }\n"
                    "    fn add_scaled(&self, x: i32) {\n"
                    "        *self.total += x * self.factor;\n"
                    "    }\n"
                    "    fn value(&self) -> i32 { self.total.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let m = Metrics::new(3, 5); m.add_scaled(4); assert_eq!(m.value(), 23); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::atomic::{AtomicI32, Ordering};\n"
                    "struct Metrics { total: AtomicI32, factor: i32 }\n"
                    "impl Metrics {\n"
                    "    fn new(init: i32, factor: i32) -> Self { Self { total: AtomicI32::new(init), factor } }\n"
                    "    fn add_scaled(&self, x: i32) {\n"
                    "        self.total.fetch_add(x * self.factor, Ordering::SeqCst);\n"
                    "    }\n"
                    "    fn value(&self) -> i32 { self.total.load(Ordering::SeqCst) }\n"
                    "}\n"
                    "fn main() { let m = Metrics::new(3, 5); m.add_scaled(4); assert_eq!(m.value(), 23); }\n"
                ),
            },
            {
                "id": "v9_c3_f12_atomic_add_t2",
                "family": "atomic_fetch_add",
                "buggy": (
                    "mod telemetry {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub fn record_batch(sizes: &[usize], acc: &AtomicUsize) -> usize {\n"
                    "        for &sz in sizes {\n"
                    "            if sz > 0 { *acc += sz; }\n"
                    "        }\n"
                    "        acc.load(Ordering::SeqCst)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = std::sync::atomic::AtomicUsize::new(1); assert_eq!(telemetry::record_batch(&[0, 4, 6], &a), 11); }\n"
                ),
                "_oracle_gold": (
                    "mod telemetry {\n"
                    "    use std::sync::atomic::{AtomicUsize, Ordering};\n"
                    "    pub fn record_batch(sizes: &[usize], acc: &AtomicUsize) -> usize {\n"
                    "        for &sz in sizes {\n"
                    "            if sz > 0 { acc.fetch_add(sz, Ordering::SeqCst); }\n"
                    "        }\n"
                    "        acc.load(Ordering::SeqCst)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = std::sync::atomic::AtomicUsize::new(1); assert_eq!(telemetry::record_batch(&[0, 4, 6], &a), 11); }\n"
                ),
            },
        ],
    },
}
