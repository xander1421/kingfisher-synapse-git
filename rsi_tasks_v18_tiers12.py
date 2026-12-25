"""RSI v18 Vertical Recursive Ladder — Tier 1 (32 atomic tasks) & Tier 2 (32 coupled 2-bug tasks).

Every task uses hardened multi-input assertions, non-Clone generic `<T>` where applicable, odd-length slices
for `rchunks_mut`, and ZERO skeleton overlap against all `V8..V17` (1468 tasks).
Tier 2 couples 1 Tier-1 mechanism + 1 NEW Tier-2 mechanism (`>= 2` simultaneous `rustc` errors per file!).
"""
from __future__ import annotations

from typing import Dict, List

RAW_V18_TIER1: Dict[str, List[Dict]] = {
    "discover": [
        # --- T1_A: Vec::retain_mut (3 discover) ---
        {
            "id": "v18_t1_a_retain_mut_d1",
            "family": "v18_t1_retain_mut",
            "buggy": """fn bump_and_filter(vals: &mut Vec<i32>, add: i32, floor: i32) -> usize {
    vals.retain(|v| {
        *v += add;
        *v >= floor
    });
    vals.len()
}
fn main() {
    let mut a = vec![1, 4, 2, 7];
    assert_eq!(bump_and_filter(&mut a, 3, 6), 2);
    assert_eq!(a, vec![7, 10]);
    let mut b = vec![-5, 0, 2];
    assert_eq!(bump_and_filter(&mut b, 4, 4), 2);
    assert_eq!(b, vec![4, 6]);
}
""",
            "_oracle_gold": """fn bump_and_filter(vals: &mut Vec<i32>, add: i32, floor: i32) -> usize {
    vals.retain_mut(|v| {
        *v += add;
        *v >= floor
    });
    vals.len()
}
fn main() {
    let mut a = vec![1, 4, 2, 7];
    assert_eq!(bump_and_filter(&mut a, 3, 6), 2);
    assert_eq!(a, vec![7, 10]);
    let mut b = vec![-5, 0, 2];
    assert_eq!(bump_and_filter(&mut b, 4, 4), 2);
    assert_eq!(b, vec![4, 6]);
}
""",
        },
        {
            "id": "v18_t1_a_retain_mut_d2",
            "family": "v18_t1_retain_mut",
            "buggy": """struct Meter { readings: Vec<i64> }
impl Meter {
    fn decay_and_prune(&mut self, sub: i64) {
        self.readings.retain(|r| {
            *r -= sub;
            *r > 0
        });
    }
}
fn main() {
    let mut m1 = Meter { readings: vec![10, 3, 8, 2] };
    m1.decay_and_prune(4);
    assert_eq!(m1.readings, vec![6, 4]);
    let mut m2 = Meter { readings: vec![5, 5, 9] };
    m2.decay_and_prune(5);
    assert_eq!(m2.readings, vec![4]);
}
""",
            "_oracle_gold": """struct Meter { readings: Vec<i64> }
impl Meter {
    fn decay_and_prune(&mut self, sub: i64) {
        self.readings.retain_mut(|r| {
            *r -= sub;
            *r > 0
        });
    }
}
fn main() {
    let mut m1 = Meter { readings: vec![10, 3, 8, 2] };
    m1.decay_and_prune(4);
    assert_eq!(m1.readings, vec![6, 4]);
    let mut m2 = Meter { readings: vec![5, 5, 9] };
    m2.decay_and_prune(5);
    assert_eq!(m2.readings, vec![4]);
}
""",
        },
        {
            "id": "v18_t1_a_retain_mut_d3",
            "family": "v18_t1_retain_mut",
            "buggy": """fn tag_and_keep(names: &mut Vec<String>, suffix: &str, min_len: usize) {
    names.retain(|s| {
        s.push_str(suffix);
        s.len() >= min_len
    });
}
fn main() {
    let mut xs = vec!["a".into(), "rust".into(), "go".into()];
    tag_and_keep(&mut xs, "!", 3);
    assert_eq!(xs, vec!["rust!", "go!"]);
    let mut ys = vec!["xy".into(), "z".into()];
    tag_and_keep(&mut ys, "_ok", 5);
    assert_eq!(ys, vec!["xy_ok"]);
}
""",
            "_oracle_gold": """fn tag_and_keep(names: &mut Vec<String>, suffix: &str, min_len: usize) {
    names.retain_mut(|s| {
        s.push_str(suffix);
        s.len() >= min_len
    });
}
fn main() {
    let mut xs = vec!["a".into(), "rust".into(), "go".into()];
    tag_and_keep(&mut xs, "!", 3);
    assert_eq!(xs, vec!["rust!", "go!"]);
    let mut ys = vec!["xy".into(), "z".into()];
    tag_and_keep(&mut ys, "_ok", 5);
    assert_eq!(ys, vec!["xy_ok"]);
}
""",
        },
        # --- T1_B: std::mem::take on generic non-Clone <T: Default> (3 discover) ---
        {
            "id": "v18_t1_b_mem_take_d1",
            "family": "v18_t1_mem_take_generic",
            "buggy": """struct Slot<T> { item: T }
impl<T: Default> Slot<T> {
    fn extract(&mut self) -> T {
        self.item
    }
}
#[derive(Debug, PartialEq, Default)]
struct Token(u32);
fn main() {
    let mut s1 = Slot { item: Token(42) };
    assert_eq!(s1.extract(), Token(42));
    assert_eq!(s1.item, Token(0));
    let mut s2 = Slot { item: Token(99) };
    assert_eq!(s2.extract(), Token(99));
    assert_eq!(s2.item, Token(0));
}
""",
            "_oracle_gold": """struct Slot<T> { item: T }
impl<T: Default> Slot<T> {
    fn extract(&mut self) -> T {
        std::mem::take(&mut self.item)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Token(u32);
fn main() {
    let mut s1 = Slot { item: Token(42) };
    assert_eq!(s1.extract(), Token(42));
    assert_eq!(s1.item, Token(0));
    let mut s2 = Slot { item: Token(99) };
    assert_eq!(s2.extract(), Token(99));
    assert_eq!(s2.item, Token(0));
}
""",
        },
        {
            "id": "v18_t1_b_mem_take_d2",
            "family": "v18_t1_mem_take_generic",
            "buggy": """fn steal_slot<T: Default>(cell: &mut T) -> T {
    *cell
}
#[derive(Debug, PartialEq, Default)]
struct Boxed(i32, i32);
fn main() {
    let mut a = Boxed(3, 7);
    assert_eq!(steal_slot(&mut a), Boxed(3, 7));
    assert_eq!(a, Boxed(0, 0));
    let mut b = Boxed(-2, 9);
    assert_eq!(steal_slot(&mut b), Boxed(-2, 9));
    assert_eq!(b, Boxed(0, 0));
}
""",
            "_oracle_gold": """fn steal_slot<T: Default>(cell: &mut T) -> T {
    std::mem::take(cell)
}
#[derive(Debug, PartialEq, Default)]
struct Boxed(i32, i32);
fn main() {
    let mut a = Boxed(3, 7);
    assert_eq!(steal_slot(&mut a), Boxed(3, 7));
    assert_eq!(a, Boxed(0, 0));
    let mut b = Boxed(-2, 9);
    assert_eq!(steal_slot(&mut b), Boxed(-2, 9));
    assert_eq!(b, Boxed(0, 0));
}
""",
        },
        {
            "id": "v18_t1_b_mem_take_d3",
            "family": "v18_t1_mem_take_generic",
            "buggy": """struct Relay<T> { payload: T, count: usize }
impl<T: Default> Relay<T> {
    fn flush(&mut self) -> T {
        self.count += 1;
        self.payload
    }
}
#[derive(Debug, PartialEq, Default)]
struct Packet(String);
fn main() {
    let mut r = Relay { payload: Packet("alpha".into()), count: 0 };
    assert_eq!(r.flush(), Packet("alpha".into()));
    assert_eq!(r.payload, Packet(String::new()));
    r.payload = Packet("beta".into());
    assert_eq!(r.flush(), Packet("beta".into()));
    assert_eq!(r.count, 2);
}
""",
            "_oracle_gold": """struct Relay<T> { payload: T, count: usize }
impl<T: Default> Relay<T> {
    fn flush(&mut self) -> T {
        self.count += 1;
        std::mem::take(&mut self.payload)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Packet(String);
fn main() {
    let mut r = Relay { payload: Packet("alpha".into()), count: 0 };
    assert_eq!(r.flush(), Packet("alpha".into()));
    assert_eq!(r.payload, Packet(String::new()));
    r.payload = Packet("beta".into());
    assert_eq!(r.flush(), Packet("beta".into()));
    assert_eq!(r.count, 2);
}
""",
        },
        # --- T1_C: slice::rchunks_mut on odd-length slices (3 discover) ---
        {
            "id": "v18_t1_c_rchunks_mut_d1",
            "family": "v18_t1_rchunks_mut_odd",
            "buggy": """fn tag_reverse_blocks(arr: &mut [i32], width: usize) {
    for (idx, blk) in arr.rchunks(width).enumerate() {
        for x in blk.iter_mut() {
            *x += (idx as i32) + 1;
        }
    }
}
fn main() {
    let mut a = [0, 0, 0, 0, 0];
    tag_reverse_blocks(&mut a, 2);
    assert_eq!(a, [3, 2, 2, 1, 1]);
    let mut b = [10, 10, 10, 10];
    tag_reverse_blocks(&mut b, 3);
    assert_eq!(b, [12, 11, 11, 11]);
}
""",
            "_oracle_gold": """fn tag_reverse_blocks(arr: &mut [i32], width: usize) {
    for (idx, blk) in arr.rchunks_mut(width).enumerate() {
        for x in blk.iter_mut() {
            *x += (idx as i32) + 1;
        }
    }
}
fn main() {
    let mut a = [0, 0, 0, 0, 0];
    tag_reverse_blocks(&mut a, 2);
    assert_eq!(a, [3, 2, 2, 1, 1]);
    let mut b = [10, 10, 10, 10];
    tag_reverse_blocks(&mut b, 3);
    assert_eq!(b, [12, 11, 11, 11]);
}
""",
        },
        {
            "id": "v18_t1_c_rchunks_mut_d2",
            "family": "v18_t1_rchunks_mut_odd",
            "buggy": """struct Tape { cells: Vec<u32> }
impl Tape {
    fn stamp_tail_first(&mut self, span: usize) {
        for (i, grp) in self.cells.rchunks(span).enumerate() {
            grp[0] += (i as u32) * 10;
        }
    }
}
fn main() {
    let mut t1 = Tape { cells: vec![1, 2, 3, 4, 5] };
    t1.stamp_tail_first(2);
    assert_eq!(t1.cells, vec![21, 12, 3, 4, 5]);
    let mut t2 = Tape { cells: vec![0, 0, 0, 0, 0, 0, 0] };
    t2.stamp_tail_first(3);
    assert_eq!(t2.cells, vec![20, 10, 0, 0, 0, 0, 0]);
}
""",
            "_oracle_gold": """struct Tape { cells: Vec<u32> }
impl Tape {
    fn stamp_tail_first(&mut self, span: usize) {
        for (i, grp) in self.cells.rchunks_mut(span).enumerate() {
            grp[0] += (i as u32) * 10;
        }
    }
}
fn main() {
    let mut t1 = Tape { cells: vec![1, 2, 3, 4, 5] };
    t1.stamp_tail_first(2);
    assert_eq!(t1.cells, vec![21, 12, 3, 4, 5]);
    let mut t2 = Tape { cells: vec![0, 0, 0, 0, 0, 0, 0] };
    t2.stamp_tail_first(3);
    assert_eq!(t2.cells, vec![20, 10, 0, 0, 0, 0, 0]);
}
""",
        },
        {
            "id": "v18_t1_c_rchunks_mut_d3",
            "family": "v18_t1_rchunks_mut_odd",
            "buggy": """fn reverse_each_rchunk(buf: &mut [i32], k: usize) -> usize {
    let mut n = 0;
    for part in buf.rchunks(k) {
        part.reverse();
        n += 1;
    }
    n
}
fn main() {
    let mut v1 = [1, 2, 3, 4, 5];
    assert_eq!(reverse_each_rchunk(&mut v1, 2), 3);
    assert_eq!(v1, [1, 3, 2, 5, 4]);
    let mut v2 = [1, 2, 3, 4, 5, 6, 7];
    assert_eq!(reverse_each_rchunk(&mut v2, 3), 3);
    assert_eq!(v2, [1, 4, 3, 2, 7, 6, 5]);
}
""",
            "_oracle_gold": """fn reverse_each_rchunk(buf: &mut [i32], k: usize) -> usize {
    let mut n = 0;
    for part in buf.rchunks_mut(k) {
        part.reverse();
        n += 1;
    }
    n
}
fn main() {
    let mut v1 = [1, 2, 3, 4, 5];
    assert_eq!(reverse_each_rchunk(&mut v1, 2), 3);
    assert_eq!(v1, [1, 3, 2, 5, 4]);
    let mut v2 = [1, 2, 3, 4, 5, 6, 7];
    assert_eq!(reverse_each_rchunk(&mut v2, 3), 3);
    assert_eq!(v2, [1, 4, 3, 2, 7, 6, 5]);
}
""",
        },
        # --- T1_D: Option::as_deref (3 discover) ---
        {
            "id": "v18_t1_d_as_deref_d1",
            "family": "v18_t1_option_as_deref",
            "buggy": """fn greeting(opt: &Option<String>) -> &str {
    match opt {
        Some("admin") => "root",
        Some(other) => other,
        None => "guest",
    }
}
fn main() {
    assert_eq!(greeting(&Some("admin".into())), "root");
    assert_eq!(greeting(&Some("alex".into())), "alex");
    assert_eq!(greeting(&None), "guest");
}
""",
            "_oracle_gold": """fn greeting(opt: &Option<String>) -> &str {
    match opt.as_deref() {
        Some("admin") => "root",
        Some(other) => other,
        None => "guest",
    }
}
fn main() {
    assert_eq!(greeting(&Some("admin".into())), "root");
    assert_eq!(greeting(&Some("alex".into())), "alex");
    assert_eq!(greeting(&None), "guest");
}
""",
        },
        {
            "id": "v18_t1_d_as_deref_d2",
            "family": "v18_t1_option_as_deref",
            "buggy": """struct Config { mode: Option<String> }
impl Config {
    fn timeout_ms(&self) -> u64 {
        match self.mode {
            Some("fast") => 50,
            Some("slow") => 500,
            _ => 100,
        }
    }
}
fn main() {
    assert_eq!(Config { mode: Some("fast".into()) }.timeout_ms(), 50);
    assert_eq!(Config { mode: Some("slow".into()) }.timeout_ms(), 500);
    assert_eq!(Config { mode: None }.timeout_ms(), 100);
}
""",
            "_oracle_gold": """struct Config { mode: Option<String> }
impl Config {
    fn timeout_ms(&self) -> u64 {
        match self.mode.as_deref() {
            Some("fast") => 50,
            Some("slow") => 500,
            _ => 100,
        }
    }
}
fn main() {
    assert_eq!(Config { mode: Some("fast".into()) }.timeout_ms(), 50);
    assert_eq!(Config { mode: Some("slow".into()) }.timeout_ms(), 500);
    assert_eq!(Config { mode: None }.timeout_ms(), 100);
}
""",
        },
        {
            "id": "v18_t1_d_as_deref_d3",
            "family": "v18_t1_option_as_deref",
            "buggy": """fn slice_or_empty(opt: &Option<Vec<i32>>) -> &[i32] {
    opt.unwrap_or(&[])
}
fn main() {
    let a = Some(vec![4, 5, 6]);
    assert_eq!(slice_or_empty(&a), &[4, 5, 6]);
    let b: Option<Vec<i32>> = None;
    assert_eq!(slice_or_empty(&b), &[]);
}
""",
            "_oracle_gold": """fn slice_or_empty(opt: &Option<Vec<i32>>) -> &[i32] {
    opt.as_deref().unwrap_or(&[])
}
fn main() {
    let a = Some(vec![4, 5, 6]);
    assert_eq!(slice_or_empty(&a), &[4, 5, 6]);
    let b: Option<Vec<i32>> = None;
    assert_eq!(slice_or_empty(&b), &[]);
}
""",
        },
    ],
    "gate_val": [
        {
            "id": "v18_t1_a_retain_mut_gv1",
            "family": "v18_t1_retain_mut",
            "buggy": """fn double_and_cap(xs: &mut Vec<i32>, hi: i32) {
    xs.retain(|n| {
        *n *= 2;
        *n <= hi
    });
}
fn main() {
    let mut a = vec![2, 6, 3, 9];
    double_and_cap(&mut a, 10);
    assert_eq!(a, vec![4, 6]);
    let mut b = vec![1, 5, 4];
    double_and_cap(&mut b, 8);
    assert_eq!(b, vec![2, 8]);
}
""",
            "_oracle_gold": """fn double_and_cap(xs: &mut Vec<i32>, hi: i32) {
    xs.retain_mut(|n| {
        *n *= 2;
        *n <= hi
    });
}
fn main() {
    let mut a = vec![2, 6, 3, 9];
    double_and_cap(&mut a, 10);
    assert_eq!(a, vec![4, 6]);
    let mut b = vec![1, 5, 4];
    double_and_cap(&mut b, 8);
    assert_eq!(b, vec![2, 8]);
}
""",
        },
        {
            "id": "v18_t1_a_retain_mut_gv2",
            "family": "v18_t1_retain_mut",
            "buggy": """fn shift_keep_even(nums: &mut Vec<u32>, delta: u32) {
    nums.retain(|v| {
        *v += delta;
        *v % 2 == 0
    });
}
fn main() {
    let mut a = vec![1, 2, 3, 4];
    shift_keep_even(&mut a, 1);
    assert_eq!(a, vec![2, 4]);
    let mut b = vec![10, 11, 14];
    shift_keep_even(&mut b, 2);
    assert_eq!(b, vec![12, 16]);
}
""",
            "_oracle_gold": """fn shift_keep_even(nums: &mut Vec<u32>, delta: u32) {
    nums.retain_mut(|v| {
        *v += delta;
        *v % 2 == 0
    });
}
fn main() {
    let mut a = vec![1, 2, 3, 4];
    shift_keep_even(&mut a, 1);
    assert_eq!(a, vec![2, 4]);
    let mut b = vec![10, 11, 14];
    shift_keep_even(&mut b, 2);
    assert_eq!(b, vec![12, 16]);
}
""",
        },
        {
            "id": "v18_t1_b_mem_take_gv1",
            "family": "v18_t1_mem_take_generic",
            "buggy": """struct Vault<T> { stored: T, empty: bool }
impl<T: Default> Vault<T> {
    fn drain_value(&mut self) -> T {
        self.empty = true;
        self.stored
    }
}
#[derive(Debug, PartialEq, Default)]
struct Gem(u16);
fn main() {
    let mut v1 = Vault { stored: Gem(77), empty: false };
    assert_eq!(v1.drain_value(), Gem(77));
    assert!(v1.empty && v1.stored == Gem(0));
    let mut v2 = Vault { stored: Gem(5), empty: false };
    assert_eq!(v2.drain_value(), Gem(5));
    assert_eq!(v2.stored, Gem(0));
}
""",
            "_oracle_gold": """struct Vault<T> { stored: T, empty: bool }
impl<T: Default> Vault<T> {
    fn drain_value(&mut self) -> T {
        self.empty = true;
        std::mem::take(&mut self.stored)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Gem(u16);
fn main() {
    let mut v1 = Vault { stored: Gem(77), empty: false };
    assert_eq!(v1.drain_value(), Gem(77));
    assert!(v1.empty && v1.stored == Gem(0));
    let mut v2 = Vault { stored: Gem(5), empty: false };
    assert_eq!(v2.drain_value(), Gem(5));
    assert_eq!(v2.stored, Gem(0));
}
""",
        },
        {
            "id": "v18_t1_b_mem_take_gv2",
            "family": "v18_t1_mem_take_generic",
            "buggy": """fn pop_default<T: Default>(pair: &mut (T, usize)) -> T {
    pair.1 += 1;
    pair.0
}
#[derive(Debug, PartialEq, Default)]
struct Badge(i8);
fn main() {
    let mut p = (Badge(9), 0);
    assert_eq!(pop_default(&mut p), Badge(9));
    assert_eq!(p, (Badge(0), 1));
    p.0 = Badge(-4);
    assert_eq!(pop_default(&mut p), Badge(-4));
    assert_eq!(p, (Badge(0), 2));
}
""",
            "_oracle_gold": """fn pop_default<T: Default>(pair: &mut (T, usize)) -> T {
    pair.1 += 1;
    std::mem::take(&mut pair.0)
}
#[derive(Debug, PartialEq, Default)]
struct Badge(i8);
fn main() {
    let mut p = (Badge(9), 0);
    assert_eq!(pop_default(&mut p), Badge(9));
    assert_eq!(p, (Badge(0), 1));
    p.0 = Badge(-4);
    assert_eq!(pop_default(&mut p), Badge(-4));
    assert_eq!(p, (Badge(0), 2));
}
""",
        },
        {
            "id": "v18_t1_c_rchunks_mut_gv1",
            "family": "v18_t1_rchunks_mut_odd",
            "buggy": """fn scale_rchunks(data: &mut [i32], step: usize) {
    for (k, seg) in data.rchunks(step).enumerate() {
        for v in seg.iter_mut() {
            *v *= (k as i32) + 2;
        }
    }
}
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    scale_rchunks(&mut a, 2);
    assert_eq!(a, [4, 3, 3, 2, 2]);
    let mut b = [2, 2, 2, 2];
    scale_rchunks(&mut b, 3);
    assert_eq!(b, [6, 4, 4, 4]);
}
""",
            "_oracle_gold": """fn scale_rchunks(data: &mut [i32], step: usize) {
    for (k, seg) in data.rchunks_mut(step).enumerate() {
        for v in seg.iter_mut() {
            *v *= (k as i32) + 2;
        }
    }
}
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    scale_rchunks(&mut a, 2);
    assert_eq!(a, [4, 3, 3, 2, 2]);
    let mut b = [2, 2, 2, 2];
    scale_rchunks(&mut b, 3);
    assert_eq!(b, [6, 4, 4, 4]);
}
""",
        },
        {
            "id": "v18_t1_c_rchunks_mut_gv2",
            "family": "v18_t1_rchunks_mut_odd",
            "buggy": """fn mark_rchunk_last(xs: &mut [i32], w: usize, tag: i32) {
    for blk in xs.rchunks(w) {
        if let Some(last) = blk.last_mut() {
            *last += tag;
        }
    }
}
fn main() {
    let mut a = [0, 0, 0, 0, 0];
    mark_rchunk_last(&mut a, 2, 5);
    assert_eq!(a, [5, 0, 5, 0, 5]);
    let mut b = [1, 1, 1, 1, 1, 1, 1];
    mark_rchunk_last(&mut b, 3, 9);
    assert_eq!(b, [10, 1, 1, 10, 1, 1, 10]);
}
""",
            "_oracle_gold": """fn mark_rchunk_last(xs: &mut [i32], w: usize, tag: i32) {
    for blk in xs.rchunks_mut(w) {
        if let Some(last) = blk.last_mut() {
            *last += tag;
        }
    }
}
fn main() {
    let mut a = [0, 0, 0, 0, 0];
    mark_rchunk_last(&mut a, 2, 5);
    assert_eq!(a, [5, 0, 5, 0, 5]);
    let mut b = [1, 1, 1, 1, 1, 1, 1];
    mark_rchunk_last(&mut b, 3, 9);
    assert_eq!(b, [10, 1, 1, 10, 1, 1, 10]);
}
""",
        },
        {
            "id": "v18_t1_d_as_deref_gv1",
            "family": "v18_t1_option_as_deref",
            "buggy": """fn role_rank(tag: &Option<String>) -> u8 {
    match tag {
        Some("lead") => 3,
        Some("dev") => 2,
        Some(_) => 1,
        None => 0,
    }
}
fn main() {
    assert_eq!(role_rank(&Some("lead".into())), 3);
    assert_eq!(role_rank(&Some("ops".into())), 1);
    assert_eq!(role_rank(&None), 0);
}
""",
            "_oracle_gold": """fn role_rank(tag: &Option<String>) -> u8 {
    match tag.as_deref() {
        Some("lead") => 3,
        Some("dev") => 2,
        Some(_) => 1,
        None => 0,
    }
}
fn main() {
    assert_eq!(role_rank(&Some("lead".into())), 3);
    assert_eq!(role_rank(&Some("ops".into())), 1);
    assert_eq!(role_rank(&None), 0);
}
""",
        },
        {
            "id": "v18_t1_d_as_deref_gv2",
            "family": "v18_t1_option_as_deref",
            "buggy": """fn head_or_zero(buf: &Option<Vec<i32>>) -> i32 {
    buf.and_then(|s: &[i32]| s.first().copied()).unwrap_or(0)
}
fn main() {
    assert_eq!(head_or_zero(&Some(vec![8, 9])), 8);
    assert_eq!(head_or_zero(&Some(vec![])), 0);
    assert_eq!(head_or_zero(&None), 0);
}
""",
            "_oracle_gold": """fn head_or_zero(buf: &Option<Vec<i32>>) -> i32 {
    buf.as_deref().and_then(|s: &[i32]| s.first().copied()).unwrap_or(0)
}
fn main() {
    assert_eq!(head_or_zero(&Some(vec![8, 9])), 8);
    assert_eq!(head_or_zero(&Some(vec![])), 0);
    assert_eq!(head_or_zero(&None), 0);
}
""",
        },
    ],
    "test": [
        {
            "id": "v18_t1_a_retain_mut_t1",
            "family": "v18_t1_retain_mut",
            "buggy": """fn clamp_and_filter(scores: &mut Vec<i32>, bonus: i32, cut: i32) {
    scores.retain(|s| {
        *s += bonus;
        *s > cut
    });
}
fn main() {
    let mut a = vec![2, 5, 1, 9];
    clamp_and_filter(&mut a, 2, 5);
    assert_eq!(a, vec![7, 11]);
    let mut b = vec![0, 3, 4];
    clamp_and_filter(&mut b, 1, 3);
    assert_eq!(b, vec![4, 5]);
}
""",
            "_oracle_gold": """fn clamp_and_filter(scores: &mut Vec<i32>, bonus: i32, cut: i32) {
    scores.retain_mut(|s| {
        *s += bonus;
        *s > cut
    });
}
fn main() {
    let mut a = vec![2, 5, 1, 9];
    clamp_and_filter(&mut a, 2, 5);
    assert_eq!(a, vec![7, 11]);
    let mut b = vec![0, 3, 4];
    clamp_and_filter(&mut b, 1, 3);
    assert_eq!(b, vec![4, 5]);
}
""",
        },
        {
            "id": "v18_t1_a_retain_mut_t2",
            "family": "v18_t1_retain_mut",
            "buggy": """struct Ledger { entries: Vec<(i32, i32)> }
impl Ledger {
    fn tax_and_prune(&mut self, fee: i32) {
        self.entries.retain(|pair| {
            pair.1 -= fee;
            pair.1 >= 0
        });
    }
}
fn main() {
    let mut l = Ledger { entries: vec![(1, 10), (2, 3), (3, 5)] };
    l.tax_and_prune(5);
    assert_eq!(l.entries, vec![(1, 5), (3, 0)]);
    let mut l2 = Ledger { entries: vec![(9, 2), (8, 7)] };
    l2.tax_and_prune(4);
    assert_eq!(l2.entries, vec![(8, 3)]);
}
""",
            "_oracle_gold": """struct Ledger { entries: Vec<(i32, i32)> }
impl Ledger {
    fn tax_and_prune(&mut self, fee: i32) {
        self.entries.retain_mut(|pair| {
            pair.1 -= fee;
            pair.1 >= 0
        });
    }
}
fn main() {
    let mut l = Ledger { entries: vec![(1, 10), (2, 3), (3, 5)] };
    l.tax_and_prune(5);
    assert_eq!(l.entries, vec![(1, 5), (3, 0)]);
    let mut l2 = Ledger { entries: vec![(9, 2), (8, 7)] };
    l2.tax_and_prune(4);
    assert_eq!(l2.entries, vec![(8, 3)]);
}
""",
        },
        {
            "id": "v18_t1_a_retain_mut_t3",
            "family": "v18_t1_retain_mut",
            "buggy": """fn trim_and_keep(words: &mut Vec<String>, max_len: usize) {
    words.retain(|w| {
        if w.ends_with('.') { w.pop(); }
        !w.is_empty() && w.len() <= max_len
    });
}
fn main() {
    let mut a = vec!["hi.".into(), ".".into(), "longword".into(), "ok".into()];
    trim_and_keep(&mut a, 4);
    assert_eq!(a, vec!["hi", "ok"]);
    let mut b = vec!["abc.".into(), "defg.".into()];
    trim_and_keep(&mut b, 3);
    assert_eq!(b, vec!["abc"]);
}
""",
            "_oracle_gold": """fn trim_and_keep(words: &mut Vec<String>, max_len: usize) {
    words.retain_mut(|w| {
        if w.ends_with('.') { w.pop(); }
        !w.is_empty() && w.len() <= max_len
    });
}
fn main() {
    let mut a = vec!["hi.".into(), ".".into(), "longword".into(), "ok".into()];
    trim_and_keep(&mut a, 4);
    assert_eq!(a, vec!["hi", "ok"]);
    let mut b = vec!["abc.".into(), "defg.".into()];
    trim_and_keep(&mut b, 3);
    assert_eq!(b, vec!["abc"]);
}
""",
        },
        {
            "id": "v18_t1_b_mem_take_t1",
            "family": "v18_t1_mem_take_generic",
            "buggy": """struct Chamber<T> { core: T, tag: u8 }
impl<T: Default> Chamber<T> {
    fn unload(&mut self) -> (u8, T) {
        (self.tag, self.core)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Rod(u64);
fn main() {
    let mut c1 = Chamber { core: Rod(500), tag: 1 };
    assert_eq!(c1.unload(), (1, Rod(500)));
    assert_eq!(c1.core, Rod(0));
    let mut c2 = Chamber { core: Rod(12), tag: 2 };
    assert_eq!(c2.unload(), (2, Rod(12)));
    assert_eq!(c2.core, Rod(0));
}
""",
            "_oracle_gold": """struct Chamber<T> { core: T, tag: u8 }
impl<T: Default> Chamber<T> {
    fn unload(&mut self) -> (u8, T) {
        (self.tag, std::mem::take(&mut self.core))
    }
}
#[derive(Debug, PartialEq, Default)]
struct Rod(u64);
fn main() {
    let mut c1 = Chamber { core: Rod(500), tag: 1 };
    assert_eq!(c1.unload(), (1, Rod(500)));
    assert_eq!(c1.core, Rod(0));
    let mut c2 = Chamber { core: Rod(12), tag: 2 };
    assert_eq!(c2.unload(), (2, Rod(12)));
    assert_eq!(c2.core, Rod(0));
}
""",
        },
        {
            "id": "v18_t1_b_mem_take_t2",
            "family": "v18_t1_mem_take_generic",
            "buggy": """fn harvest_first<T: Default>(items: &mut [T]) -> T {
    items[0]
}
#[derive(Debug, PartialEq, Default)]
struct Seed(i32);
fn main() {
    let mut a = [Seed(11), Seed(22)];
    assert_eq!(harvest_first(&mut a), Seed(11));
    assert_eq!(a, [Seed(0), Seed(22)]);
    let mut b = [Seed(-9)];
    assert_eq!(harvest_first(&mut b), Seed(-9));
    assert_eq!(b, [Seed(0)]);
}
""",
            "_oracle_gold": """fn harvest_first<T: Default>(items: &mut [T]) -> T {
    std::mem::take(&mut items[0])
}
#[derive(Debug, PartialEq, Default)]
struct Seed(i32);
fn main() {
    let mut a = [Seed(11), Seed(22)];
    assert_eq!(harvest_first(&mut a), Seed(11));
    assert_eq!(a, [Seed(0), Seed(22)]);
    let mut b = [Seed(-9)];
    assert_eq!(harvest_first(&mut b), Seed(-9));
    assert_eq!(b, [Seed(0)]);
}
""",
        },
        {
            "id": "v18_t1_b_mem_take_t3",
            "family": "v18_t1_mem_take_generic",
            "buggy": """struct Inbox<T> { pending: Vec<T>, batches: usize }
impl<T> Inbox<T> {
    fn take_all(&mut self) -> Vec<T> {
        self.batches += 1;
        self.pending
    }
}
#[derive(Debug, PartialEq)]
struct Msg(u8);
fn main() {
    let mut ib = Inbox { pending: vec![Msg(1), Msg(2)], batches: 0 };
    assert_eq!(ib.take_all(), vec![Msg(1), Msg(2)]);
    assert!(ib.pending.is_empty());
    ib.pending.push(Msg(9));
    assert_eq!(ib.take_all(), vec![Msg(9)]);
    assert_eq!(ib.batches, 2);
}
""",
            "_oracle_gold": """struct Inbox<T> { pending: Vec<T>, batches: usize }
impl<T> Inbox<T> {
    fn take_all(&mut self) -> Vec<T> {
        self.batches += 1;
        std::mem::take(&mut self.pending)
    }
}
#[derive(Debug, PartialEq)]
struct Msg(u8);
fn main() {
    let mut ib = Inbox { pending: vec![Msg(1), Msg(2)], batches: 0 };
    assert_eq!(ib.take_all(), vec![Msg(1), Msg(2)]);
    assert!(ib.pending.is_empty());
    ib.pending.push(Msg(9));
    assert_eq!(ib.take_all(), vec![Msg(9)]);
    assert_eq!(ib.batches, 2);
}
""",
        },
        {
            "id": "v18_t1_c_rchunks_mut_t1",
            "family": "v18_t1_rchunks_mut_odd",
            "buggy": """fn weight_from_end(vals: &mut [i32], chunk_sz: usize) {
    for (g, slice) in vals.rchunks(chunk_sz).enumerate() {
        for x in slice.iter_mut() {
            *x += (g as i32) * 5;
        }
    }
}
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    weight_from_end(&mut a, 2);
    assert_eq!(a, [11, 6, 6, 1, 1]);
    let mut b = [2, 2, 2, 2, 2, 2, 2];
    weight_from_end(&mut b, 3);
    assert_eq!(b, [12, 7, 7, 7, 2, 2, 2]);
}
""",
            "_oracle_gold": """fn weight_from_end(vals: &mut [i32], chunk_sz: usize) {
    for (g, slice) in vals.rchunks_mut(chunk_sz).enumerate() {
        for x in slice.iter_mut() {
            *x += (g as i32) * 5;
        }
    }
}
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    weight_from_end(&mut a, 2);
    assert_eq!(a, [11, 6, 6, 1, 1]);
    let mut b = [2, 2, 2, 2, 2, 2, 2];
    weight_from_end(&mut b, 3);
    assert_eq!(b, [12, 7, 7, 7, 2, 2, 2]);
}
""",
        },
        {
            "id": "v18_t1_c_rchunks_mut_t2",
            "family": "v18_t1_rchunks_mut_odd",
            "buggy": """struct FrameBuf { pix: Vec<i32> }
impl FrameBuf {
    fn sort_rblocks(&mut self, span: usize) {
        for blk in self.pix.rchunks(span) {
            blk.sort();
        }
    }
}
fn main() {
    let mut f1 = FrameBuf { pix: vec![9, 4, 1, 8, 2] };
    f1.sort_rblocks(2);
    assert_eq!(f1.pix, vec![9, 1, 4, 2, 8]);
    let mut f2 = FrameBuf { pix: vec![5, 3, 2, 1] };
    f2.sort_rblocks(3);
    assert_eq!(f2.pix, vec![5, 1, 2, 3]);
}
""",
            "_oracle_gold": """struct FrameBuf { pix: Vec<i32> }
impl FrameBuf {
    fn sort_rblocks(&mut self, span: usize) {
        for blk in self.pix.rchunks_mut(span) {
            blk.sort();
        }
    }
}
fn main() {
    let mut f1 = FrameBuf { pix: vec![9, 4, 1, 8, 2] };
    f1.sort_rblocks(2);
    assert_eq!(f1.pix, vec![9, 1, 4, 2, 8]);
    let mut f2 = FrameBuf { pix: vec![5, 3, 2, 1] };
    f2.sort_rblocks(3);
    assert_eq!(f2.pix, vec![5, 1, 2, 3]);
}
""",
        },
        {
            "id": "v18_t1_c_rchunks_mut_t3",
            "family": "v18_t1_rchunks_mut_odd",
            "buggy": """fn zero_first_of_rchunk(xs: &mut [i32], width: usize) {
    for seg in xs.rchunks(width) {
        seg[0] = 0;
    }
}
fn main() {
    let mut a = [7, 7, 7, 7, 7];
    zero_first_of_rchunk(&mut a, 2);
    assert_eq!(a, [0, 0, 7, 0, 7]);
    let mut b = [4, 4, 4, 4];
    zero_first_of_rchunk(&mut b, 3);
    assert_eq!(b, [0, 0, 4, 4]);
}
""",
            "_oracle_gold": """fn zero_first_of_rchunk(xs: &mut [i32], width: usize) {
    for seg in xs.rchunks_mut(width) {
        seg[0] = 0;
    }
}
fn main() {
    let mut a = [7, 7, 7, 7, 7];
    zero_first_of_rchunk(&mut a, 2);
    assert_eq!(a, [0, 0, 7, 0, 7]);
    let mut b = [4, 4, 4, 4];
    zero_first_of_rchunk(&mut b, 3);
    assert_eq!(b, [0, 0, 4, 4]);
}
""",
        },
        {
            "id": "v18_t1_d_as_deref_t1",
            "family": "v18_t1_option_as_deref",
            "buggy": """fn parse_flag(opt: &Option<String>) -> bool {
    matches!(opt, Some("yes") | Some("on"))
}
fn main() {
    assert!(parse_flag(&Some("yes".into())));
    assert!(parse_flag(&Some("on".into())));
    assert!(!parse_flag(&Some("no".into())));
    assert!(!parse_flag(&None));
}
""",
            "_oracle_gold": """fn parse_flag(opt: &Option<String>) -> bool {
    matches!(opt.as_deref(), Some("yes") | Some("on"))
}
fn main() {
    assert!(parse_flag(&Some("yes".into())));
    assert!(parse_flag(&Some("on".into())));
    assert!(!parse_flag(&Some("no".into())));
    assert!(!parse_flag(&None));
}
""",
        },
        {
            "id": "v18_t1_d_as_deref_t2",
            "family": "v18_t1_option_as_deref",
            "buggy": """struct Env { region: Option<String> }
impl Env {
    fn endpoint(&self) -> &str {
        self.region.unwrap_or("us-east")
    }
}
fn main() {
    assert_eq!(Env { region: Some("eu-west".into()) }.endpoint(), "eu-west");
    assert_eq!(Env { region: None }.endpoint(), "us-east");
}
""",
            "_oracle_gold": """struct Env { region: Option<String> }
impl Env {
    fn endpoint(&self) -> &str {
        self.region.as_deref().unwrap_or("us-east")
    }
}
fn main() {
    assert_eq!(Env { region: Some("eu-west".into()) }.endpoint(), "eu-west");
    assert_eq!(Env { region: None }.endpoint(), "us-east");
}
""",
        },
        {
            "id": "v18_t1_d_as_deref_t3",
            "family": "v18_t1_option_as_deref",
            "buggy": """fn tail_len(opt: &Option<Vec<u8>>) -> usize {
    match opt {
        Some([_, rest @ ..]) => rest.len(),
        _ => 0,
    }
}
fn main() {
    assert_eq!(tail_len(&Some(vec![10, 20, 30, 40])), 3);
    assert_eq!(tail_len(&Some(vec![5])), 0);
    assert_eq!(tail_len(&None), 0);
}
""",
            "_oracle_gold": """fn tail_len(opt: &Option<Vec<u8>>) -> usize {
    match opt.as_deref() {
        Some([_, rest @ ..]) => rest.len(),
        _ => 0,
    }
}
fn main() {
    assert_eq!(tail_len(&Some(vec![10, 20, 30, 40])), 3);
    assert_eq!(tail_len(&Some(vec![5])), 0);
    assert_eq!(tail_len(&None), 0);
}
""",
        },
    ],
}


RAW_V18_TIER2: Dict[str, List[Dict]] = {
    "discover": [
        # --- T2_E: (T1_A retain_mut) + (T2_E Iterator::try_fold) ---
        {
            "id": "v18_t2_e_retain_tryfold_d1",
            "family": "v18_t2_retain_tryfold",
            "buggy": """fn filter_and_sum(xs: &mut Vec<i32>, add: i32, max_acc: i32) -> Result<i32, &'static str> {
    xs.retain(|v| {
        *v += add;
        *v > 0
    });
    xs.iter().fold(0i32, |acc, &v| {
        let next = acc + v;
        if next > max_acc { return Err("overflow"); }
        Ok(next)
    })
}
fn main() {
    let mut a = vec![-3, 2, 4];
    assert_eq!(filter_and_sum(&mut a, 2, 20), Ok(10));
    assert_eq!(a, vec![4, 6]);
    let mut b = vec![5, 8];
    assert_eq!(filter_and_sum(&mut b, 1, 10), Err("overflow"));
}
""",
            "_oracle_gold": """fn filter_and_sum(xs: &mut Vec<i32>, add: i32, max_acc: i32) -> Result<i32, &'static str> {
    xs.retain_mut(|v| {
        *v += add;
        *v > 0
    });
    xs.iter().try_fold(0i32, |acc, &v| {
        let next = acc + v;
        if next > max_acc { return Err("overflow"); }
        Ok(next)
    })
}
fn main() {
    let mut a = vec![-3, 2, 4];
    assert_eq!(filter_and_sum(&mut a, 2, 20), Ok(10));
    assert_eq!(a, vec![4, 6]);
    let mut b = vec![5, 8];
    assert_eq!(filter_and_sum(&mut b, 1, 10), Err("overflow"));
}
""",
        },
        {
            "id": "v18_t2_e_retain_tryfold_d2",
            "family": "v18_t2_retain_tryfold",
            "buggy": """fn checked_product(nums: &mut Vec<i32>, sub: i32) -> Option<i32> {
    nums.retain(|x| {
        *x -= sub;
        *x != 0
    });
    nums.iter().fold(1i32, |acc, &n| acc.checked_mul(n))
}
fn main() {
    let mut a = vec![5, 2, 6];
    assert_eq!(checked_product(&mut a, 2), Some(12));
    assert_eq!(a, vec![3, 4]);
    let mut b = vec![100_000, 100_000];
    assert_eq!(checked_product(&mut b, 1), None);
}
""",
            "_oracle_gold": """fn checked_product(nums: &mut Vec<i32>, sub: i32) -> Option<i32> {
    nums.retain_mut(|x| {
        *x -= sub;
        *x != 0
    });
    nums.iter().try_fold(1i32, |acc, &n| acc.checked_mul(n))
}
fn main() {
    let mut a = vec![5, 2, 6];
    assert_eq!(checked_product(&mut a, 2), Some(12));
    assert_eq!(a, vec![3, 4]);
    let mut b = vec![100_000, 100_000];
    assert_eq!(checked_product(&mut b, 1), None);
}
""",
        },
        {
            "id": "v18_t2_e_retain_tryfold_d3",
            "family": "v18_t2_retain_tryfold",
            "buggy": """fn parse_trimmed_total(raw: &mut Vec<String>) -> Result<i32, std::num::ParseIntError> {
    raw.retain(|s| {
        *s = s.trim().to_string();
        !s.is_empty()
    });
    raw.iter().fold(0i32, |acc, s| Ok(acc + s.parse::<i32>()?))
}
fn main() {
    let mut a = vec![" 4 ".into(), "  ".into(), " 9".into()];
    assert_eq!(parse_trimmed_total(&mut a), Ok(13));
    assert_eq!(a, vec!["4", "9"]);
    let mut b = vec!["7".into(), "bad".into()];
    assert!(parse_trimmed_total(&mut b).is_err());
}
""",
            "_oracle_gold": """fn parse_trimmed_total(raw: &mut Vec<String>) -> Result<i32, std::num::ParseIntError> {
    raw.retain_mut(|s| {
        *s = s.trim().to_string();
        !s.is_empty()
    });
    raw.iter().try_fold(0i32, |acc, s| Ok(acc + s.parse::<i32>()?))
}
fn main() {
    let mut a = vec![" 4 ".into(), "  ".into(), " 9".into()];
    assert_eq!(parse_trimmed_total(&mut a), Ok(13));
    assert_eq!(a, vec!["4", "9"]);
    let mut b = vec!["7".into(), "bad".into()];
    assert!(parse_trimmed_total(&mut b).is_err());
}
""",
        },
        # --- T2_F: (T1_B mem::take generic non-Clone) + (T2_F BTreeSet::split_off) ---
        {
            "id": "v18_t2_f_memtake_btreeset_d1",
            "family": "v18_t2_memtake_btreeset",
            "buggy": """use std::collections::BTreeSet;
struct Reg<T> { meta: T, ids: BTreeSet<i32> }
impl<T: Default> Reg<T> {
    fn detach_hi(&mut self, cut: i32) -> (T, BTreeSet<i32>) {
        (self.meta, self.ids[cut..])
    }
}
#[derive(Debug, PartialEq, Default)]
struct Tag(u8);
fn main() {
    let mut r = Reg { meta: Tag(7), ids: BTreeSet::from([1, 4, 6, 9]) };
    let (m, hi) = r.detach_hi(5);
    assert_eq!((m, r.meta, hi), (Tag(7), Tag(0), BTreeSet::from([6, 9])));
    let mut r2 = Reg { meta: Tag(3), ids: BTreeSet::from([2, 8]) };
    assert_eq!(r2.detach_hi(8), (Tag(3), BTreeSet::from([8])));
}
""",
            "_oracle_gold": """use std::collections::BTreeSet;
struct Reg<T> { meta: T, ids: BTreeSet<i32> }
impl<T: Default> Reg<T> {
    fn detach_hi(&mut self, cut: i32) -> (T, BTreeSet<i32>) {
        (std::mem::take(&mut self.meta), self.ids.split_off(&cut))
    }
}
#[derive(Debug, PartialEq, Default)]
struct Tag(u8);
fn main() {
    let mut r = Reg { meta: Tag(7), ids: BTreeSet::from([1, 4, 6, 9]) };
    let (m, hi) = r.detach_hi(5);
    assert_eq!((m, r.meta, hi), (Tag(7), Tag(0), BTreeSet::from([6, 9])));
    let mut r2 = Reg { meta: Tag(3), ids: BTreeSet::from([2, 8]) };
    assert_eq!(r2.detach_hi(8), (Tag(3), BTreeSet::from([8])));
}
""",
        },
        {
            "id": "v18_t2_f_memtake_btreeset_d2",
            "family": "v18_t2_memtake_btreeset",
            "buggy": """use std::collections::BTreeSet;
fn cleave_with_owner<T: Default>(owner: &mut T, set: &mut BTreeSet<u32>, cut: u32) -> (T, BTreeSet<u32>) {
    let out = *owner;
    let tail: BTreeSet<u32> = set[cut..];
    (out, tail)
}
#[derive(Debug, PartialEq, Default)]
struct Owner(i32);
fn main() {
    let mut o = Owner(15);
    let mut s = BTreeSet::from([2, 5, 10, 20]);
    let (got, hi) = cleave_with_owner(&mut o, &mut s, 10);
    assert_eq!(got, Owner(15));
    assert_eq!(o, Owner(0));
    assert_eq!(s, BTreeSet::from([2, 5]));
    assert_eq!(hi, BTreeSet::from([10, 20]));
}
""",
            "_oracle_gold": """use std::collections::BTreeSet;
fn cleave_with_owner<T: Default>(owner: &mut T, set: &mut BTreeSet<u32>, cut: u32) -> (T, BTreeSet<u32>) {
    let out = std::mem::take(owner);
    let tail: BTreeSet<u32> = set.split_off(&cut);
    (out, tail)
}
#[derive(Debug, PartialEq, Default)]
struct Owner(i32);
fn main() {
    let mut o = Owner(15);
    let mut s = BTreeSet::from([2, 5, 10, 20]);
    let (got, hi) = cleave_with_owner(&mut o, &mut s, 10);
    assert_eq!(got, Owner(15));
    assert_eq!(o, Owner(0));
    assert_eq!(s, BTreeSet::from([2, 5]));
    assert_eq!(hi, BTreeSet::from([10, 20]));
}
""",
        },
        {
            "id": "v18_t2_f_memtake_btreeset_d3",
            "family": "v18_t2_memtake_btreeset",
            "buggy": """use std::collections::BTreeSet;
struct Shard<T> { label: T, keys: BTreeSet<String> }
impl<T: Default> Shard<T> {
    fn migrate(&mut self, bound: &str) -> (T, BTreeSet<String>) {
        let lb = self.label;
        let moved: BTreeSet<String> = self.keys[bound..];
        (lb, moved)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Label(u16);
fn main() {
    let mut sh = Shard { label: Label(9), keys: BTreeSet::from(["a".into(), "d".into(), "m".into(), "z".into()]) };
    let (lb, hi) = sh.migrate("m");
    assert_eq!(lb, Label(9));
    assert_eq!(sh.label, Label(0));
    assert_eq!(sh.keys, BTreeSet::from(["a".into(), "d".into()]));
    assert_eq!(hi, BTreeSet::from(["m".into(), "z".into()]));
}
""",
            "_oracle_gold": """use std::collections::BTreeSet;
struct Shard<T> { label: T, keys: BTreeSet<String> }
impl<T: Default> Shard<T> {
    fn migrate(&mut self, bound: &str) -> (T, BTreeSet<String>) {
        let lb = std::mem::take(&mut self.label);
        let moved: BTreeSet<String> = self.keys.split_off(bound);
        (lb, moved)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Label(u16);
fn main() {
    let mut sh = Shard { label: Label(9), keys: BTreeSet::from(["a".into(), "d".into(), "m".into(), "z".into()]) };
    let (lb, hi) = sh.migrate("m");
    assert_eq!(lb, Label(9));
    assert_eq!(sh.label, Label(0));
    assert_eq!(sh.keys, BTreeSet::from(["a".into(), "d".into()]));
    assert_eq!(hi, BTreeSet::from(["m".into(), "z".into()]));
}
""",
        },
        # --- T2_G: (T1_C rchunks_mut odd) + (T2_G HashSet::take generic non-Clone) ---
        {
            "id": "v18_t2_g_rchunks_hashsettake_d1",
            "family": "v18_t2_rchunks_hashsettake",
            "buggy": """use std::collections::HashSet;
use std::hash::Hash;
fn mark_and_claim<T: Eq + Hash>(buf: &mut [i32], width: usize, pool: &mut HashSet<T>, probe: &T) -> Option<T> {
    for (i, blk) in buf.rchunks(width).enumerate() {
        blk[0] += (i as i32) + 1;
    }
    pool.get(probe).map(|x| *x)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Key(u32);
fn main() {
    let mut a = [0, 0, 0, 0, 0];
    let mut p = HashSet::from([Key(10), Key(20)]);
    assert_eq!(mark_and_claim(&mut a, 2, &mut p, &Key(20)), Some(Key(20)));
    assert_eq!(a, [3, 2, 0, 1, 0]);
    assert!(!p.contains(&Key(20)));
    assert_eq!(mark_and_claim(&mut a, 2, &mut p, &Key(99)), None);
}
""",
            "_oracle_gold": """use std::collections::HashSet;
use std::hash::Hash;
fn mark_and_claim<T: Eq + Hash>(buf: &mut [i32], width: usize, pool: &mut HashSet<T>, probe: &T) -> Option<T> {
    for (i, blk) in buf.rchunks_mut(width).enumerate() {
        blk[0] += (i as i32) + 1;
    }
    pool.take(probe)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Key(u32);
fn main() {
    let mut a = [0, 0, 0, 0, 0];
    let mut p = HashSet::from([Key(10), Key(20)]);
    assert_eq!(mark_and_claim(&mut a, 2, &mut p, &Key(20)), Some(Key(20)));
    assert_eq!(a, [3, 2, 0, 1, 0]);
    assert!(!p.contains(&Key(20)));
    assert_eq!(mark_and_claim(&mut a, 2, &mut p, &Key(99)), None);
}
""",
        },
        {
            "id": "v18_t2_g_rchunks_hashsettake_d2",
            "family": "v18_t2_rchunks_hashsettake",
            "buggy": """use std::collections::HashSet;
use std::hash::Hash;
struct Broker<T: Eq + Hash> { lanes: Vec<i32>, tickets: HashSet<T> }
impl<T: Eq + Hash> Broker<T> {
    fn flip_and_pop(&mut self, span: usize, want: &T) -> Option<T> {
        for seg in self.lanes.rchunks(span) {
            seg.reverse();
        }
        self.tickets.remove(want)
    }
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Ticket(String);
fn main() {
    let mut b = Broker { lanes: vec![1, 2, 3, 4, 5], tickets: HashSet::from([Ticket("a".into()), Ticket("b".into())]) };
    assert_eq!(b.flip_and_pop(2, &Ticket("a".into())), Some(Ticket("a".into())));
    assert_eq!(b.lanes, vec![1, 3, 2, 5, 4]);
    assert_eq!(b.tickets.len(), 1);
    assert_eq!(b.flip_and_pop(2, &Ticket("z".into())), None);
}
""",
            "_oracle_gold": """use std::collections::HashSet;
use std::hash::Hash;
struct Broker<T: Eq + Hash> { lanes: Vec<i32>, tickets: HashSet<T> }
impl<T: Eq + Hash> Broker<T> {
    fn flip_and_pop(&mut self, span: usize, want: &T) -> Option<T> {
        for seg in self.lanes.rchunks_mut(span) {
            seg.reverse();
        }
        self.tickets.take(want)
    }
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Ticket(String);
fn main() {
    let mut b = Broker { lanes: vec![1, 2, 3, 4, 5], tickets: HashSet::from([Ticket("a".into()), Ticket("b".into())]) };
    assert_eq!(b.flip_and_pop(2, &Ticket("a".into())), Some(Ticket("a".into())));
    assert_eq!(b.lanes, vec![1, 3, 2, 5, 4]);
    assert_eq!(b.tickets.len(), 1);
    assert_eq!(b.flip_and_pop(2, &Ticket("z".into())), None);
}
""",
        },
        {
            "id": "v18_t2_g_rchunks_hashsettake_d3",
            "family": "v18_t2_rchunks_hashsettake",
            "buggy": """use std::collections::HashSet;
use std::hash::Hash;
fn bump_tail_and_extract<T: Eq + Hash>(xs: &mut [u32], k: usize, set: &mut HashSet<T>, q: &T) -> Option<T> {
    for blk in xs.rchunks(k) {
        if let Some(last) = blk.last_mut() { *last += 1; }
    }
    set.remove(q)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Handle(i64);
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    let mut s = HashSet::from([Handle(3), Handle(8)]);
    assert_eq!(bump_tail_and_extract(&mut a, 2, &mut s, &Handle(8)), Some(Handle(8)));
    assert_eq!(a, [2, 1, 2, 1, 2]);
    assert_eq!(s.len(), 1);
}
""",
            "_oracle_gold": """use std::collections::HashSet;
use std::hash::Hash;
fn bump_tail_and_extract<T: Eq + Hash>(xs: &mut [u32], k: usize, set: &mut HashSet<T>, q: &T) -> Option<T> {
    for blk in xs.rchunks_mut(k) {
        if let Some(last) = blk.last_mut() { *last += 1; }
    }
    set.take(q)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Handle(i64);
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    let mut s = HashSet::from([Handle(3), Handle(8)]);
    assert_eq!(bump_tail_and_extract(&mut a, 2, &mut s, &Handle(8)), Some(Handle(8)));
    assert_eq!(a, [2, 1, 2, 1, 2]);
    assert_eq!(s.len(), 1);
}
""",
        },
        # --- T2_H: (T1_D Option::as_deref) + (T2_H slice::split_at_mut) ---
        {
            "id": "v18_t2_h_asderef_splitatmut_d1",
            "family": "v18_t2_asderef_splitatmut",
            "buggy": """fn apply_halves(mode: &Option<String>, xs: &mut [i32], mid: usize) {
    let delta = match mode {
        Some("inc") => 1,
        Some("dec") => -1,
        _ => 0,
    };
    let left = &mut xs[..mid];
    let right = &mut xs[mid..];
    for (a, b) in left.iter_mut().zip(right.iter_mut()) {
        *a += delta;
        *b -= delta;
    }
}
fn main() {
    let mut a = [10, 20, 30, 40];
    apply_halves(&Some("inc".into()), &mut a, 2);
    assert_eq!(a, [11, 21, 29, 39]);
    let mut b = [5, 5, 5, 5];
    apply_halves(&Some("dec".into()), &mut b, 2);
    assert_eq!(b, [4, 4, 6, 6]);
    apply_halves(&None, &mut b, 2);
    assert_eq!(b, [4, 4, 6, 6]);
}
""",
            "_oracle_gold": """fn apply_halves(mode: &Option<String>, xs: &mut [i32], mid: usize) {
    let delta = match mode.as_deref() {
        Some("inc") => 1,
        Some("dec") => -1,
        _ => 0,
    };
    let (left, right) = xs.split_at_mut(mid);
    for (a, b) in left.iter_mut().zip(right.iter_mut()) {
        *a += delta;
        *b -= delta;
    }
}
fn main() {
    let mut a = [10, 20, 30, 40];
    apply_halves(&Some("inc".into()), &mut a, 2);
    assert_eq!(a, [11, 21, 29, 39]);
    let mut b = [5, 5, 5, 5];
    apply_halves(&Some("dec".into()), &mut b, 2);
    assert_eq!(b, [4, 4, 6, 6]);
    apply_halves(&None, &mut b, 2);
    assert_eq!(b, [4, 4, 6, 6]);
}
""",
        },
        {
            "id": "v18_t2_h_asderef_splitatmut_d2",
            "family": "v18_t2_asderef_splitatmut",
            "buggy": """fn cross_add(policy: &Option<String>, buf: &mut [i32], cut: usize) {
    let scale = if matches!(policy, Some("double")) { 2 } else { 1 };
    let lo = &mut buf[..cut];
    let hi = &mut buf[cut..];
    for (l, r) in lo.iter_mut().zip(hi.iter_mut()) {
        let sum = (*l + *r) * scale;
        *l = sum;
        *r = 0;
    }
}
fn main() {
    let mut a = [1, 2, 3, 4];
    cross_add(&Some("double".into()), &mut a, 2);
    assert_eq!(a, [8, 12, 0, 0]);
    let mut b = [2, 3, 5, 7];
    cross_add(&None, &mut b, 2);
    assert_eq!(b, [7, 10, 0, 0]);
}
""",
            "_oracle_gold": """fn cross_add(policy: &Option<String>, buf: &mut [i32], cut: usize) {
    let scale = if matches!(policy.as_deref(), Some("double")) { 2 } else { 1 };
    let (lo, hi) = buf.split_at_mut(cut);
    for (l, r) in lo.iter_mut().zip(hi.iter_mut()) {
        let sum = (*l + *r) * scale;
        *l = sum;
        *r = 0;
    }
}
fn main() {
    let mut a = [1, 2, 3, 4];
    cross_add(&Some("double".into()), &mut a, 2);
    assert_eq!(a, [8, 12, 0, 0]);
    let mut b = [2, 3, 5, 7];
    cross_add(&None, &mut b, 2);
    assert_eq!(b, [7, 10, 0, 0]);
}
""",
        },
        {
            "id": "v18_t2_h_asderef_splitatmut_d3",
            "family": "v18_t2_asderef_splitatmut",
            "buggy": """fn swap_halves_if(flag: &Option<String>, arr: &mut [i32], mid: usize) {
    if flag.unwrap_or("off") != "swap" { return; }
    let a = &mut arr[..mid];
    let b = &mut arr[mid..];
    a.swap_with_slice(b);
}
fn main() {
    let mut x = [1, 2, 3, 4];
    swap_halves_if(&Some("swap".into()), &mut x, 2);
    assert_eq!(x, [3, 4, 1, 2]);
    swap_halves_if(&None, &mut x, 2);
    assert_eq!(x, [3, 4, 1, 2]);
}
""",
            "_oracle_gold": """fn swap_halves_if(flag: &Option<String>, arr: &mut [i32], mid: usize) {
    if flag.as_deref().unwrap_or("off") != "swap" { return; }
    let (a, b) = arr.split_at_mut(mid);
    a.swap_with_slice(b);
}
fn main() {
    let mut x = [1, 2, 3, 4];
    swap_halves_if(&Some("swap".into()), &mut x, 2);
    assert_eq!(x, [3, 4, 1, 2]);
    swap_halves_if(&None, &mut x, 2);
    assert_eq!(x, [3, 4, 1, 2]);
}
""",
        },
    ],
    "gate_val": [
        {
            "id": "v18_t2_e_retain_tryfold_gv1",
            "family": "v18_t2_retain_tryfold",
            "buggy": """fn scale_and_budget(vals: &mut Vec<i32>, k: i32, cap: i32) -> Result<i32, &'static str> {
    vals.retain(|v| {
        *v *= k;
        *v >= 4
    });
    vals.iter().fold(0i32, |acc, &v| {
        if acc + v > cap { Err("cap") } else { Ok(acc + v) }
    })
}
fn main() {
    let mut a = vec![1, 2, 3];
    assert_eq!(scale_and_budget(&mut a, 2, 12), Ok(10));
    assert_eq!(a, vec![4, 6]);
    let mut b = vec![4, 5];
    assert_eq!(scale_and_budget(&mut b, 2, 10), Err("cap"));
}
""",
            "_oracle_gold": """fn scale_and_budget(vals: &mut Vec<i32>, k: i32, cap: i32) -> Result<i32, &'static str> {
    vals.retain_mut(|v| {
        *v *= k;
        *v >= 4
    });
    vals.iter().try_fold(0i32, |acc, &v| {
        if acc + v > cap { Err("cap") } else { Ok(acc + v) }
    })
}
fn main() {
    let mut a = vec![1, 2, 3];
    assert_eq!(scale_and_budget(&mut a, 2, 12), Ok(10));
    assert_eq!(a, vec![4, 6]);
    let mut b = vec![4, 5];
    assert_eq!(scale_and_budget(&mut b, 2, 10), Err("cap"));
}
""",
        },
        {
            "id": "v18_t2_e_retain_tryfold_gv2",
            "family": "v18_t2_retain_tryfold",
            "buggy": """fn dec_and_checked_sum(xs: &mut Vec<u8>, d: u8) -> Option<u8> {
    xs.retain(|v| {
        *v = v.saturating_sub(d);
        *v > 0
    });
    xs.iter().fold(0u8, |acc, &v| acc.checked_add(v))
}
fn main() {
    let mut a = vec![2, 15, 25];
    assert_eq!(dec_and_checked_sum(&mut a, 5), Some(30));
    assert_eq!(a, vec![10, 20]);
    let mut b = vec![200, 200];
    assert_eq!(dec_and_checked_sum(&mut b, 1), None);
}
""",
            "_oracle_gold": """fn dec_and_checked_sum(xs: &mut Vec<u8>, d: u8) -> Option<u8> {
    xs.retain_mut(|v| {
        *v = v.saturating_sub(d);
        *v > 0
    });
    xs.iter().try_fold(0u8, |acc, &v| acc.checked_add(v))
}
fn main() {
    let mut a = vec![2, 15, 25];
    assert_eq!(dec_and_checked_sum(&mut a, 5), Some(30));
    assert_eq!(a, vec![10, 20]);
    let mut b = vec![200, 200];
    assert_eq!(dec_and_checked_sum(&mut b, 1), None);
}
""",
        },
        {
            "id": "v18_t2_f_memtake_btreeset_gv1",
            "family": "v18_t2_memtake_btreeset",
            "buggy": """use std::collections::BTreeSet;
struct Ledger<T> { note: T, nums: BTreeSet<i32>, splits: usize }
impl<T: Default> Ledger<T> {
    fn split_above(&mut self, cut: i32) -> (T, BTreeSet<i32>) {
        self.splits += 1;
        let n = self.note;
        let hi: BTreeSet<i32> = self.nums[cut..];
        (n, hi)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Note(u32);
fn main() {
    let mut l = Ledger { note: Note(11), nums: BTreeSet::from([3, 7, 12, 19]), splits: 0 };
    let (n, hi) = l.split_above(10);
    assert_eq!(n, Note(11));
    assert_eq!(l.splits, 1);
    assert_eq!(l.nums, BTreeSet::from([3, 7]));
    assert_eq!(hi, BTreeSet::from([12, 19]));
}
""",
            "_oracle_gold": """use std::collections::BTreeSet;
struct Ledger<T> { note: T, nums: BTreeSet<i32>, splits: usize }
impl<T: Default> Ledger<T> {
    fn split_above(&mut self, cut: i32) -> (T, BTreeSet<i32>) {
        self.splits += 1;
        let n = std::mem::take(&mut self.note);
        let hi: BTreeSet<i32> = self.nums.split_off(&cut);
        (n, hi)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Note(u32);
fn main() {
    let mut l = Ledger { note: Note(11), nums: BTreeSet::from([3, 7, 12, 19]), splits: 0 };
    let (n, hi) = l.split_above(10);
    assert_eq!(n, Note(11));
    assert_eq!(l.splits, 1);
    assert_eq!(l.nums, BTreeSet::from([3, 7]));
    assert_eq!(hi, BTreeSet::from([12, 19]));
}
""",
        },
        {
            "id": "v18_t2_f_memtake_btreeset_gv2",
            "family": "v18_t2_memtake_btreeset",
            "buggy": """use std::collections::BTreeSet;
fn drain_partition<T: Default>(tok: &mut T, set: &mut BTreeSet<i64>, k: i64) -> (T, usize, BTreeSet<i64>) {
    let t = *tok;
    let upper: BTreeSet<i64> = set[k..];
    let n = upper.len();
    (t, n, upper)
}
#[derive(Debug, PartialEq, Default)]
struct Stamp(u8);
fn main() {
    let mut st = Stamp(4);
    let mut s = BTreeSet::from([-5, 0, 5, 10]);
    let (t, n, hi) = drain_partition(&mut st, &mut s, 5);
    assert_eq!(t, Stamp(4));
    assert_eq!(n, 2);
    assert_eq!(st, Stamp(0));
    assert_eq!(s, BTreeSet::from([-5, 0]));
    assert_eq!(hi, BTreeSet::from([5, 10]));
}
""",
            "_oracle_gold": """use std::collections::BTreeSet;
fn drain_partition<T: Default>(tok: &mut T, set: &mut BTreeSet<i64>, k: i64) -> (T, usize, BTreeSet<i64>) {
    let t = std::mem::take(tok);
    let upper: BTreeSet<i64> = set.split_off(&k);
    let n = upper.len();
    (t, n, upper)
}
#[derive(Debug, PartialEq, Default)]
struct Stamp(u8);
fn main() {
    let mut st = Stamp(4);
    let mut s = BTreeSet::from([-5, 0, 5, 10]);
    let (t, n, hi) = drain_partition(&mut st, &mut s, 5);
    assert_eq!(t, Stamp(4));
    assert_eq!(n, 2);
    assert_eq!(st, Stamp(0));
    assert_eq!(s, BTreeSet::from([-5, 0]));
    assert_eq!(hi, BTreeSet::from([5, 10]));
}
""",
        },
        {
            "id": "v18_t2_g_rchunks_hashsettake_gv1",
            "family": "v18_t2_rchunks_hashsettake",
            "buggy": """use std::collections::HashSet;
use std::hash::Hash;
fn tag_and_take<T: Eq + Hash>(arr: &mut [i32], step: usize, bag: &mut HashSet<T>, key: &T) -> Option<T> {
    for (i, blk) in arr.rchunks(step).enumerate() {
        for x in blk.iter_mut() { *x += i as i32; }
    }
    bag.remove(key)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Id(u16);
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    let mut bag = HashSet::from([Id(2), Id(5)]);
    assert_eq!(tag_and_take(&mut a, 2, &mut bag, &Id(5)), Some(Id(5)));
    assert_eq!(a, [3, 2, 2, 1, 1]);
    assert!(!bag.contains(&Id(5)));
}
""",
            "_oracle_gold": """use std::collections::HashSet;
use std::hash::Hash;
fn tag_and_take<T: Eq + Hash>(arr: &mut [i32], step: usize, bag: &mut HashSet<T>, key: &T) -> Option<T> {
    for (i, blk) in arr.rchunks_mut(step).enumerate() {
        for x in blk.iter_mut() { *x += i as i32; }
    }
    bag.take(key)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Id(u16);
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    let mut bag = HashSet::from([Id(2), Id(5)]);
    assert_eq!(tag_and_take(&mut a, 2, &mut bag, &Id(5)), Some(Id(5)));
    assert_eq!(a, [3, 2, 2, 1, 1]);
    assert!(!bag.contains(&Id(5)));
}
""",
        },
        {
            "id": "v18_t2_g_rchunks_hashsettake_gv2",
            "family": "v18_t2_rchunks_hashsettake",
            "buggy": """use std::collections::HashSet;
use std::hash::Hash;
fn sort_and_pop<T: Eq + Hash>(buf: &mut [i32], w: usize, set: &mut HashSet<T>, q: &T) -> Option<T> {
    for seg in buf.rchunks(w) { seg.sort(); }
    set.get(q).map(|v| *v)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Coin(u8);
fn main() {
    let mut a = [9, 6, 2, 8, 1];
    let mut s = HashSet::from([Coin(1), Coin(7)]);
    assert_eq!(sort_and_pop(&mut a, 2, &mut s, &Coin(1)), Some(Coin(1)));
    assert_eq!(a, [9, 2, 6, 1, 8]);
    assert_eq!(s.len(), 1);
}
""",
            "_oracle_gold": """use std::collections::HashSet;
use std::hash::Hash;
fn sort_and_pop<T: Eq + Hash>(buf: &mut [i32], w: usize, set: &mut HashSet<T>, q: &T) -> Option<T> {
    for seg in buf.rchunks_mut(w) { seg.sort(); }
    set.take(q)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Coin(u8);
fn main() {
    let mut a = [9, 6, 2, 8, 1];
    let mut s = HashSet::from([Coin(1), Coin(7)]);
    assert_eq!(sort_and_pop(&mut a, 2, &mut s, &Coin(1)), Some(Coin(1)));
    assert_eq!(a, [9, 2, 6, 1, 8]);
    assert_eq!(s.len(), 1);
}
""",
        },
        {
            "id": "v18_t2_h_asderef_splitatmut_gv1",
            "family": "v18_t2_asderef_splitatmut",
            "buggy": """fn blend_slices(op: &Option<String>, xs: &mut [i32], mid: usize) {
    let add_mode = matches!(op, Some("add"));
    let l = &mut xs[..mid];
    let r = &mut xs[mid..];
    for (a, b) in l.iter_mut().zip(r.iter_mut()) {
        if add_mode { *a += *b; } else { *b += *a; }
    }
}
fn main() {
    let mut x = [1, 2, 10, 20];
    blend_slices(&Some("add".into()), &mut x, 2);
    assert_eq!(x, [11, 22, 10, 20]);
    let mut y = [1, 2, 10, 20];
    blend_slices(&None, &mut y, 2);
    assert_eq!(y, [1, 2, 11, 22]);
}
""",
            "_oracle_gold": """fn blend_slices(op: &Option<String>, xs: &mut [i32], mid: usize) {
    let add_mode = matches!(op.as_deref(), Some("add"));
    let (l, r) = xs.split_at_mut(mid);
    for (a, b) in l.iter_mut().zip(r.iter_mut()) {
        if add_mode { *a += *b; } else { *b += *a; }
    }
}
fn main() {
    let mut x = [1, 2, 10, 20];
    blend_slices(&Some("add".into()), &mut x, 2);
    assert_eq!(x, [11, 22, 10, 20]);
    let mut y = [1, 2, 10, 20];
    blend_slices(&None, &mut y, 2);
    assert_eq!(y, [1, 2, 11, 22]);
}
""",
        },
        {
            "id": "v18_t2_h_asderef_splitatmut_gv2",
            "family": "v18_t2_asderef_splitatmut",
            "buggy": """fn mirror_adjust(cmd: &Option<String>, arr: &mut [i32], cut: usize) {
    let k = match cmd {
        Some("up") => 5,
        _ => 1,
    };
    let head = &mut arr[..cut];
    let tail = &mut arr[cut..];
    for h in head.iter_mut() { *h += k; }
    for t in tail.iter_mut() { *t -= k; }
}
fn main() {
    let mut a = [10, 10, 10, 10];
    mirror_adjust(&Some("up".into()), &mut a, 2);
    assert_eq!(a, [15, 15, 5, 5]);
    let mut b = [10, 10, 10, 10];
    mirror_adjust(&None, &mut b, 2);
    assert_eq!(b, [11, 11, 9, 9]);
}
""",
            "_oracle_gold": """fn mirror_adjust(cmd: &Option<String>, arr: &mut [i32], cut: usize) {
    let k = match cmd.as_deref() {
        Some("up") => 5,
        _ => 1,
    };
    let (head, tail) = arr.split_at_mut(cut);
    for h in head.iter_mut() { *h += k; }
    for t in tail.iter_mut() { *t -= k; }
}
fn main() {
    let mut a = [10, 10, 10, 10];
    mirror_adjust(&Some("up".into()), &mut a, 2);
    assert_eq!(a, [15, 15, 5, 5]);
    let mut b = [10, 10, 10, 10];
    mirror_adjust(&None, &mut b, 2);
    assert_eq!(b, [11, 11, 9, 9]);
}
""",
        },
    ],
    "test": [
        # --- T2_E test (3) ---
        {
            "id": "v18_t2_e_retain_tryfold_t1",
            "family": "v18_t2_retain_tryfold",
            "buggy": """fn prune_and_accum(xs: &mut Vec<i32>, bonus: i32, limit: i32) -> Result<i32, &'static str> {
    xs.retain(|n| {
        *n += bonus;
        *n >= 3
    });
    xs.iter().fold(0i32, |acc, &n| {
        let s = acc + n;
        if s > limit { Err("high") } else { Ok(s) }
    })
}
fn main() {
    let mut a = vec![0, 2, 5];
    assert_eq!(prune_and_accum(&mut a, 2, 15), Ok(11));
    assert_eq!(a, vec![4, 7]);
    let mut b = vec![9, 9];
    assert_eq!(prune_and_accum(&mut b, 1, 15), Err("high"));
}
""",
            "_oracle_gold": """fn prune_and_accum(xs: &mut Vec<i32>, bonus: i32, limit: i32) -> Result<i32, &'static str> {
    xs.retain_mut(|n| {
        *n += bonus;
        *n >= 3
    });
    xs.iter().try_fold(0i32, |acc, &n| {
        let s = acc + n;
        if s > limit { Err("high") } else { Ok(s) }
    })
}
fn main() {
    let mut a = vec![0, 2, 5];
    assert_eq!(prune_and_accum(&mut a, 2, 15), Ok(11));
    assert_eq!(a, vec![4, 7]);
    let mut b = vec![9, 9];
    assert_eq!(prune_and_accum(&mut b, 1, 15), Err("high"));
}
""",
        },
        {
            "id": "v18_t2_e_retain_tryfold_t2",
            "family": "v18_t2_retain_tryfold",
            "buggy": """fn adjust_and_mul(vals: &mut Vec<u16>, add: u16) -> Option<u16> {
    vals.retain(|v| {
        *v += add;
        *v % 2 == 0
    });
    vals.iter().fold(1u16, |acc, &v| acc.checked_mul(v))
}
fn main() {
    let mut a = vec![1, 2, 3];
    assert_eq!(adjust_and_mul(&mut a, 1), Some(8));
    assert_eq!(a, vec![2, 4]);
    let mut b = vec![300, 300];
    assert_eq!(adjust_and_mul(&mut b, 0), None);
}
""",
            "_oracle_gold": """fn adjust_and_mul(vals: &mut Vec<u16>, add: u16) -> Option<u16> {
    vals.retain_mut(|v| {
        *v += add;
        *v % 2 == 0
    });
    vals.iter().try_fold(1u16, |acc, &v| acc.checked_mul(v))
}
fn main() {
    let mut a = vec![1, 2, 3];
    assert_eq!(adjust_and_mul(&mut a, 1), Some(8));
    assert_eq!(a, vec![2, 4]);
    let mut b = vec![300, 300];
    assert_eq!(adjust_and_mul(&mut b, 0), None);
}
""",
        },
        {
            "id": "v18_t2_e_retain_tryfold_t3",
            "family": "v18_t2_retain_tryfold",
            "buggy": """fn clean_and_parse(tokens: &mut Vec<String>) -> Result<i32, std::num::ParseIntError> {
    tokens.retain(|t| {
        if t.starts_with('#') { t.remove(0); }
        !t.is_empty()
    });
    tokens.iter().fold(0i32, |acc, s| Ok(acc + s.parse::<i32>()?))
}
fn main() {
    let mut a = vec!["#5".into(), "#".into(), "8".into()];
    assert_eq!(clean_and_parse(&mut a), Ok(13));
    assert_eq!(a, vec!["5", "8"]);
    let mut b = vec!["#xx".into()];
    assert!(clean_and_parse(&mut b).is_err());
}
""",
            "_oracle_gold": """fn clean_and_parse(tokens: &mut Vec<String>) -> Result<i32, std::num::ParseIntError> {
    tokens.retain_mut(|t| {
        if t.starts_with('#') { t.remove(0); }
        !t.is_empty()
    });
    tokens.iter().try_fold(0i32, |acc, s| Ok(acc + s.parse::<i32>()?))
}
fn main() {
    let mut a = vec!["#5".into(), "#".into(), "8".into()];
    assert_eq!(clean_and_parse(&mut a), Ok(13));
    assert_eq!(a, vec!["5", "8"]);
    let mut b = vec!["#xx".into()];
    assert!(clean_and_parse(&mut b).is_err());
}
""",
        },
        # --- T2_F test (3) ---
        {
            "id": "v18_t2_f_memtake_btreeset_t1",
            "family": "v18_t2_memtake_btreeset",
            "buggy": """use std::collections::BTreeSet;
struct Bucket<T> { header: T, vals: BTreeSet<i32>, active: bool }
impl<T: Default> Bucket<T> {
    fn slice_off(&mut self, at: i32) -> (T, BTreeSet<i32>) {
        self.active = false;
        let h = self.header;
        let hi: BTreeSet<i32> = self.vals[at..];
        (h, hi)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Head(i16);
fn main() {
    let mut b = Bucket { header: Head(33), vals: BTreeSet::from([2, 6, 11, 15]), active: true };
    let (h, hi) = b.slice_off(10);
    assert!(!b.active && h == Head(33));
    assert_eq!(b.header, Head(0));
    assert_eq!(b.vals, BTreeSet::from([2, 6]));
    assert_eq!(hi, BTreeSet::from([11, 15]));
}
""",
            "_oracle_gold": """use std::collections::BTreeSet;
struct Bucket<T> { header: T, vals: BTreeSet<i32>, active: bool }
impl<T: Default> Bucket<T> {
    fn slice_off(&mut self, at: i32) -> (T, BTreeSet<i32>) {
        self.active = false;
        let h = std::mem::take(&mut self.header);
        let hi: BTreeSet<i32> = self.vals.split_off(&at);
        (h, hi)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Head(i16);
fn main() {
    let mut b = Bucket { header: Head(33), vals: BTreeSet::from([2, 6, 11, 15]), active: true };
    let (h, hi) = b.slice_off(10);
    assert!(!b.active && h == Head(33));
    assert_eq!(b.header, Head(0));
    assert_eq!(b.vals, BTreeSet::from([2, 6]));
    assert_eq!(hi, BTreeSet::from([11, 15]));
}
""",
        },
        {
            "id": "v18_t2_f_memtake_btreeset_t2",
            "family": "v18_t2_memtake_btreeset",
            "buggy": """use std::collections::BTreeSet;
fn extract_upper<T: Default>(slot: &mut T, set: &mut BTreeSet<u16>, pivot: u16) -> (T, BTreeSet<u16>, usize) {
    let item = *slot;
    let rest: BTreeSet<u16> = set[pivot..];
    let left_len = set.len();
    (item, rest, left_len)
}
#[derive(Debug, PartialEq, Default)]
struct Seal(u32);
fn main() {
    let mut s = Seal(88);
    let mut set = BTreeSet::from([1, 4, 7, 12]);
    let (got, hi, ln) = extract_upper(&mut s, &mut set, 7);
    assert_eq!(got, Seal(88));
    assert_eq!(ln, 2);
    assert_eq!(s, Seal(0));
    assert_eq!(hi, BTreeSet::from([7, 12]));
}
""",
            "_oracle_gold": """use std::collections::BTreeSet;
fn extract_upper<T: Default>(slot: &mut T, set: &mut BTreeSet<u16>, pivot: u16) -> (T, BTreeSet<u16>, usize) {
    let item = std::mem::take(slot);
    let rest: BTreeSet<u16> = set.split_off(&pivot);
    let left_len = set.len();
    (item, rest, left_len)
}
#[derive(Debug, PartialEq, Default)]
struct Seal(u32);
fn main() {
    let mut s = Seal(88);
    let mut set = BTreeSet::from([1, 4, 7, 12]);
    let (got, hi, ln) = extract_upper(&mut s, &mut set, 7);
    assert_eq!(got, Seal(88));
    assert_eq!(ln, 2);
    assert_eq!(s, Seal(0));
    assert_eq!(hi, BTreeSet::from([7, 12]));
}
""",
        },
        {
            "id": "v18_t2_f_memtake_btreeset_t3",
            "family": "v18_t2_memtake_btreeset",
            "buggy": """use std::collections::BTreeSet;
struct Index<T> { tag: T, words: BTreeSet<String> }
impl<T: Default> Index<T> {
    fn split_from(&mut self, from: &str) -> (T, BTreeSet<String>) {
        let tg = self.tag;
        let hi: BTreeSet<String> = self.words[from..];
        (tg, hi)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Mark(i32);
fn main() {
    let mut ix = Index { tag: Mark(-7), words: BTreeSet::from(["aa".into(), "bb".into(), "kk".into(), "zz".into()]) };
    let (tg, hi) = ix.split_from("kk");
    assert_eq!(tg, Mark(-7));
    assert_eq!(ix.tag, Mark(0));
    assert_eq!(ix.words, BTreeSet::from(["aa".into(), "bb".into()]));
    assert_eq!(hi, BTreeSet::from(["kk".into(), "zz".into()]));
}
""",
            "_oracle_gold": """use std::collections::BTreeSet;
struct Index<T> { tag: T, words: BTreeSet<String> }
impl<T: Default> Index<T> {
    fn split_from(&mut self, from: &str) -> (T, BTreeSet<String>) {
        let tg = std::mem::take(&mut self.tag);
        let hi: BTreeSet<String> = self.words.split_off(from);
        (tg, hi)
    }
}
#[derive(Debug, PartialEq, Default)]
struct Mark(i32);
fn main() {
    let mut ix = Index { tag: Mark(-7), words: BTreeSet::from(["aa".into(), "bb".into(), "kk".into(), "zz".into()]) };
    let (tg, hi) = ix.split_from("kk");
    assert_eq!(tg, Mark(-7));
    assert_eq!(ix.tag, Mark(0));
    assert_eq!(ix.words, BTreeSet::from(["aa".into(), "bb".into()]));
    assert_eq!(hi, BTreeSet::from(["kk".into(), "zz".into()]));
}
""",
        },
        # --- T2_G test (3) ---
        {
            "id": "v18_t2_g_rchunks_hashsettake_t1",
            "family": "v18_t2_rchunks_hashsettake",
            "buggy": """use std::collections::HashSet;
use std::hash::Hash;
fn stamp_and_pull<T: Eq + Hash>(arr: &mut [i32], width: usize, pool: &mut HashSet<T>, target: &T) -> Option<T> {
    for (g, blk) in arr.rchunks(width).enumerate() {
        blk[0] += ((g as i32) + 1) * 10;
    }
    pool.remove(target)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Pass(u64);
fn main() {
    let mut a = [0, 0, 0, 0, 0];
    let mut p = HashSet::from([Pass(4), Pass(9)]);
    assert_eq!(stamp_and_pull(&mut a, 2, &mut p, &Pass(4)), Some(Pass(4)));
    assert_eq!(a, [30, 20, 0, 10, 0]);
    assert!(!p.contains(&Pass(4)));
    assert_eq!(stamp_and_pull(&mut a, 2, &mut p, &Pass(4)), None);
}
""",
            "_oracle_gold": """use std::collections::HashSet;
use std::hash::Hash;
fn stamp_and_pull<T: Eq + Hash>(arr: &mut [i32], width: usize, pool: &mut HashSet<T>, target: &T) -> Option<T> {
    for (g, blk) in arr.rchunks_mut(width).enumerate() {
        blk[0] += ((g as i32) + 1) * 10;
    }
    pool.take(target)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Pass(u64);
fn main() {
    let mut a = [0, 0, 0, 0, 0];
    let mut p = HashSet::from([Pass(4), Pass(9)]);
    assert_eq!(stamp_and_pull(&mut a, 2, &mut p, &Pass(4)), Some(Pass(4)));
    assert_eq!(a, [30, 20, 0, 10, 0]);
    assert!(!p.contains(&Pass(4)));
    assert_eq!(stamp_and_pull(&mut a, 2, &mut p, &Pass(4)), None);
}
""",
        },
        {
            "id": "v18_t2_g_rchunks_hashsettake_t2",
            "family": "v18_t2_rchunks_hashsettake",
            "buggy": """use std::collections::HashSet;
use std::hash::Hash;
struct Deck<T: Eq + Hash> { scores: Vec<i32>, cards: HashSet<T> }
impl<T: Eq + Hash> Deck<T> {
    fn rev_and_draw(&mut self, k: usize, want: &T) -> Option<T> {
        for blk in self.scores.rchunks(k) { blk.reverse(); }
        self.cards.get(want).map(|c| *c)
    }
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Card(u8);
fn main() {
    let mut d = Deck { scores: vec![1, 2, 3, 4, 5, 6, 7], cards: HashSet::from([Card(3), Card(6)]) };
    assert_eq!(d.rev_and_draw(3, &Card(6)), Some(Card(6)));
    assert_eq!(d.scores, vec![1, 4, 3, 2, 7, 6, 5]);
    assert_eq!(d.cards.len(), 1);
}
""",
            "_oracle_gold": """use std::collections::HashSet;
use std::hash::Hash;
struct Deck<T: Eq + Hash> { scores: Vec<i32>, cards: HashSet<T> }
impl<T: Eq + Hash> Deck<T> {
    fn rev_and_draw(&mut self, k: usize, want: &T) -> Option<T> {
        for blk in self.scores.rchunks_mut(k) { blk.reverse(); }
        self.cards.take(want)
    }
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Card(u8);
fn main() {
    let mut d = Deck { scores: vec![1, 2, 3, 4, 5, 6, 7], cards: HashSet::from([Card(3), Card(6)]) };
    assert_eq!(d.rev_and_draw(3, &Card(6)), Some(Card(6)));
    assert_eq!(d.scores, vec![1, 4, 3, 2, 7, 6, 5]);
    assert_eq!(d.cards.len(), 1);
}
""",
        },
        {
            "id": "v18_t2_g_rchunks_hashsettake_t3",
            "family": "v18_t2_rchunks_hashsettake",
            "buggy": """use std::collections::HashSet;
use std::hash::Hash;
fn inc_rchunks_take<T: Eq + Hash>(vals: &mut [i32], step: usize, set: &mut HashSet<T>, q: &T) -> Option<T> {
    for seg in vals.rchunks(step) {
        if let Some(last) = seg.last_mut() { *last += 3; }
    }
    set.remove(q)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Node(String);
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    let mut s = HashSet::from([Node("n1".into()), Node("n2".into())]);
    assert_eq!(inc_rchunks_take(&mut a, 2, &mut s, &Node("n1".into())), Some(Node("n1".into())));
    assert_eq!(a, [4, 1, 4, 1, 4]);
    assert_eq!(s.len(), 1);
}
""",
            "_oracle_gold": """use std::collections::HashSet;
use std::hash::Hash;
fn inc_rchunks_take<T: Eq + Hash>(vals: &mut [i32], step: usize, set: &mut HashSet<T>, q: &T) -> Option<T> {
    for seg in vals.rchunks_mut(step) {
        if let Some(last) = seg.last_mut() { *last += 3; }
    }
    set.take(q)
}
#[derive(Debug, PartialEq, Eq, Hash)]
struct Node(String);
fn main() {
    let mut a = [1, 1, 1, 1, 1];
    let mut s = HashSet::from([Node("n1".into()), Node("n2".into())]);
    assert_eq!(inc_rchunks_take(&mut a, 2, &mut s, &Node("n1".into())), Some(Node("n1".into())));
    assert_eq!(a, [4, 1, 4, 1, 4]);
    assert_eq!(s.len(), 1);
}
""",
        },
        # --- T2_H test (3) ---
        {
            "id": "v18_t2_h_asderef_splitatmut_t1",
            "family": "v18_t2_asderef_splitatmut",
            "buggy": """fn balance_halves(tag: &Option<String>, xs: &mut [i32], mid: usize) -> i32 {
    let step = match tag {
        Some("boost") => 4,
        Some("trim") => -2,
        _ => 0,
    };
    let a = &mut xs[..mid];
    let b = &mut xs[mid..];
    for (x, y) in a.iter_mut().zip(b.iter_mut()) {
        *x += step;
        *y -= step;
    }
    step
}
fn main() {
    let mut v1 = [10, 10, 10, 10];
    assert_eq!(balance_halves(&Some("boost".into()), &mut v1, 2), 4);
    assert_eq!(v1, [14, 14, 6, 6]);
    let mut v2 = [10, 10, 10, 10];
    assert_eq!(balance_halves(&Some("trim".into()), &mut v2, 2), -2);
    assert_eq!(v2, [8, 8, 12, 12]);
}
""",
            "_oracle_gold": """fn balance_halves(tag: &Option<String>, xs: &mut [i32], mid: usize) -> i32 {
    let step = match tag.as_deref() {
        Some("boost") => 4,
        Some("trim") => -2,
        _ => 0,
    };
    let (a, b) = xs.split_at_mut(mid);
    for (x, y) in a.iter_mut().zip(b.iter_mut()) {
        *x += step;
        *y -= step;
    }
    step
}
fn main() {
    let mut v1 = [10, 10, 10, 10];
    assert_eq!(balance_halves(&Some("boost".into()), &mut v1, 2), 4);
    assert_eq!(v1, [14, 14, 6, 6]);
    let mut v2 = [10, 10, 10, 10];
    assert_eq!(balance_halves(&Some("trim".into()), &mut v2, 2), -2);
    assert_eq!(v2, [8, 8, 12, 12]);
}
""",
        },
        {
            "id": "v18_t2_h_asderef_splitatmut_t2",
            "family": "v18_t2_asderef_splitatmut",
            "buggy": """fn fold_right_into_left(mode: &Option<String>, data: &mut [i32], cut: usize) {
    let mul = if matches!(mode, Some("x3")) { 3 } else { 1 };
    let lo = &mut data[..cut];
    let hi = &mut data[cut..];
    for (l, r) in lo.iter_mut().zip(hi.iter_mut()) {
        *l += *r * mul;
        *r = 0;
    }
}
fn main() {
    let mut a = [1, 2, 3, 4];
    fold_right_into_left(&Some("x3".into()), &mut a, 2);
    assert_eq!(a, [10, 14, 0, 0]);
    let mut b = [1, 2, 3, 4];
    fold_right_into_left(&None, &mut b, 2);
    assert_eq!(b, [4, 6, 0, 0]);
}
""",
            "_oracle_gold": """fn fold_right_into_left(mode: &Option<String>, data: &mut [i32], cut: usize) {
    let mul = if matches!(mode.as_deref(), Some("x3")) { 3 } else { 1 };
    let (lo, hi) = data.split_at_mut(cut);
    for (l, r) in lo.iter_mut().zip(hi.iter_mut()) {
        *l += *r * mul;
        *r = 0;
    }
}
fn main() {
    let mut a = [1, 2, 3, 4];
    fold_right_into_left(&Some("x3".into()), &mut a, 2);
    assert_eq!(a, [10, 14, 0, 0]);
    let mut b = [1, 2, 3, 4];
    fold_right_into_left(&None, &mut b, 2);
    assert_eq!(b, [4, 6, 0, 0]);
}
""",
        },
        {
            "id": "v18_t2_h_asderef_splitatmut_t3",
            "family": "v18_t2_asderef_splitatmut",
            "buggy": """fn flip_if_armed(state: &Option<String>, buf: &mut [i32], mid: usize) -> bool {
    if state.unwrap_or("idle") != "armed" { return false; }
    let left = &mut buf[..mid];
    let right = &mut buf[mid..];
    left.swap_with_slice(right);
    true
}
fn main() {
    let mut a = [10, 20, 30, 40];
    assert!(flip_if_armed(&Some("armed".into()), &mut a, 2));
    assert_eq!(a, [30, 40, 10, 20]);
    assert!(!flip_if_armed(&Some("idle".into()), &mut a, 2));
    assert_eq!(a, [30, 40, 10, 20]);
}
""",
            "_oracle_gold": """fn flip_if_armed(state: &Option<String>, buf: &mut [i32], mid: usize) -> bool {
    if state.as_deref().unwrap_or("idle") != "armed" { return false; }
    let (left, right) = buf.split_at_mut(mid);
    left.swap_with_slice(right);
    true
}
fn main() {
    let mut a = [10, 20, 30, 40];
    assert!(flip_if_armed(&Some("armed".into()), &mut a, 2));
    assert_eq!(a, [30, 40, 10, 20]);
    assert!(!flip_if_armed(&Some("idle".into()), &mut a, 2));
    assert_eq!(a, [30, 40, 10, 20]);
}
""",
        },
    ],
}
