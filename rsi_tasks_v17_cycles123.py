"""Hardened Multi-Input, Generic-Non-Clone, Edge-Case RSI v17 Tasks — Cycles 1, 2, 3 (`12` families, `84` tasks).

Built strictly AFTER `rust_doc_tool.py` and the two-stage architectural sandbox (`14/14` exploits blocked) were
frozen and committed at `c13e5b4` (with the V16 sibling-method boost removed).

Anti-shortcut guarantees across all tasks:
  - `swap` uses generic `<T>` (NO `Clone` bound!) tested on non-`Clone` structs -> `.clone()` fails to compile!
  - `chunks_mut` uses ODD-LENGTH arrays asserting the trailing partial chunk is mutated -> `chunks_exact_mut` fails runtime!
  - `PathBuf::with_extension` and all other families assert MULTIPLE distinct inputs -> hardcoded literals fail runtime!
  - `0 / 1306` normalized AST skeleton overlap against ALL prior tasks in `V8..V16`!
"""
from __future__ import annotations

from typing import Dict, List

RAW_V17_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict]]] = {
    # =========================================================================
    # CYCLE 1: Generic Non-Clone Swap, Odd-Length chunks_mut, split_off & rotate_left
    # =========================================================================
    1: {
        "discover": [
            # --- Family 1.1: v17_slice_swap_generic_t (generic <T>, non-Clone!) ---
            {
                "id": "v17_c1_f01_swap_gen_d1",
                "family": "v17_slice_swap_generic_t",
                "buggy": (
                    "fn swap_ends<T>(xs: &mut [T]) {\n"
                    "    let last = xs.len() - 1;\n"
                    "    let tmp = xs[0];\n"
                    "    xs[0] = xs[last];\n"
                    "    xs[last] = tmp;\n"
                    "}\n"
                    "fn main() { struct Item(u32); let mut v = vec![Item(1), Item(2), Item(3)]; swap_ends(&mut v); assert_eq!(v[0].0, 3); assert_eq!(v[2].0, 1); }\n"
                ),
                "_oracle_gold": (
                    "fn swap_ends<T>(xs: &mut [T]) {\n"
                    "    let last = xs.len() - 1;\n"
                    "    xs.swap(0, last);\n"
                    "}\n"
                    "fn main() { struct Item(u32); let mut v = vec![Item(1), Item(2), Item(3)]; swap_ends(&mut v); assert_eq!(v[0].0, 3); assert_eq!(v[2].0, 1); }\n"
                ),
            },
            {
                "id": "v17_c1_f01_swap_gen_d2",
                "family": "v17_slice_swap_generic_t",
                "buggy": (
                    "struct SlotRow<T> { items: Vec<T> }\n"
                    "impl<T> SlotRow<T> {\n"
                    "    fn trade(&mut self, i: usize, j: usize) {\n"
                    "        let hold = self.items[i];\n"
                    "        self.items[i] = self.items[j];\n"
                    "        self.items[j] = hold;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Tok(i32); let mut r = SlotRow { items: vec![Tok(7), Tok(8), Tok(9)] }; r.trade(0, 2); assert_eq!(r.items[0].0, 9); assert_eq!(r.items[2].0, 7); }\n"
                ),
                "_oracle_gold": (
                    "struct SlotRow<T> { items: Vec<T> }\n"
                    "impl<T> SlotRow<T> {\n"
                    "    fn trade(&mut self, i: usize, j: usize) {\n"
                    "        self.items.swap(i, j);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Tok(i32); let mut r = SlotRow { items: vec![Tok(7), Tok(8), Tok(9)] }; r.trade(0, 2); assert_eq!(r.items[0].0, 9); assert_eq!(r.items[2].0, 7); }\n"
                ),
            },
            {
                "id": "v17_c1_f01_swap_gen_d3",
                "family": "v17_slice_swap_generic_t",
                "buggy": (
                    "fn swap_adjacent<T>(buf: &mut Vec<T>, idx: usize) {\n"
                    "    let cur = buf[idx];\n"
                    "    buf[idx] = buf[idx + 1];\n"
                    "    buf[idx + 1] = cur;\n"
                    "}\n"
                    "fn main() { struct Boxed(u8); let mut b = vec![Boxed(4), Boxed(5), Boxed(6)]; swap_adjacent(&mut b, 1); assert_eq!(b[1].0, 6); assert_eq!(b[2].0, 5); }\n"
                ),
                "_oracle_gold": (
                    "fn swap_adjacent<T>(buf: &mut Vec<T>, idx: usize) {\n"
                    "    buf.swap(idx, idx + 1);\n"
                    "}\n"
                    "fn main() { struct Boxed(u8); let mut b = vec![Boxed(4), Boxed(5), Boxed(6)]; swap_adjacent(&mut b, 1); assert_eq!(b[1].0, 6); assert_eq!(b[2].0, 5); }\n"
                ),
            },
            # --- Family 1.2: v17_slice_chunks_mut_odd (odd length defeats chunks_exact_mut!) ---
            {
                "id": "v17_c1_f02_chunks_odd_d1",
                "family": "v17_slice_chunks_mut_odd",
                "buggy": (
                    "fn bump_chunk_starts(xs: &mut [i32], width: usize, add: i32) -> usize {\n"
                    "    let mut touched = 0;\n"
                    "    for ch in xs.chunks(width) {\n"
                    "        ch[0] += add;\n"
                    "        touched += 1;\n"
                    "    }\n"
                    "    touched\n"
                    "}\n"
                    "fn main() { let mut a = [1, 2, 3, 4, 5]; assert_eq!(bump_chunk_starts(&mut a, 2, 10), 3); assert_eq!(a, [11, 2, 13, 4, 15]); }\n"
                ),
                "_oracle_gold": (
                    "fn bump_chunk_starts(xs: &mut [i32], width: usize, add: i32) -> usize {\n"
                    "    let mut touched = 0;\n"
                    "    for ch in xs.chunks_mut(width) {\n"
                    "        ch[0] += add;\n"
                    "        touched += 1;\n"
                    "    }\n"
                    "    touched\n"
                    "}\n"
                    "fn main() { let mut a = [1, 2, 3, 4, 5]; assert_eq!(bump_chunk_starts(&mut a, 2, 10), 3); assert_eq!(a, [11, 2, 13, 4, 15]); }\n"
                ),
            },
            {
                "id": "v17_c1_f02_chunks_odd_d2",
                "family": "v17_slice_chunks_mut_odd",
                "buggy": (
                    "struct StripBuf { data: Vec<u8>, step: usize, cleared: usize }\n"
                    "impl StripBuf {\n"
                    "    fn zero_tails(&mut self) -> usize {\n"
                    "        for seg in self.data.chunks(self.step) {\n"
                    "            if let Some(last) = seg.last_mut() { *last = 0; self.cleared += 1; }\n"
                    "        }\n"
                    "        self.cleared\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = StripBuf { data: vec![4, 5, 6, 7, 8], step: 2, cleared: 0 }; assert_eq!(b.zero_tails(), 3); assert_eq!(b.data, vec![4, 0, 6, 0, 0]); }\n"
                ),
                "_oracle_gold": (
                    "struct StripBuf { data: Vec<u8>, step: usize, cleared: usize }\n"
                    "impl StripBuf {\n"
                    "    fn zero_tails(&mut self) -> usize {\n"
                    "        for seg in self.data.chunks_mut(self.step) {\n"
                    "            if let Some(last) = seg.last_mut() { *last = 0; self.cleared += 1; }\n"
                    "        }\n"
                    "        self.cleared\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = StripBuf { data: vec![4, 5, 6, 7, 8], step: 2, cleared: 0 }; assert_eq!(b.zero_tails(), 3); assert_eq!(b.data, vec![4, 0, 6, 0, 0]); }\n"
                ),
            },
            {
                "id": "v17_c1_f02_chunks_odd_d3",
                "family": "v17_slice_chunks_mut_odd",
                "buggy": (
                    "fn reverse_segments(nums: &mut [i32], sz: usize) -> i32 {\n"
                    "    let mut acc = 0;\n"
                    "    for blk in nums.chunks(sz) {\n"
                    "        blk.reverse();\n"
                    "        acc += blk[0];\n"
                    "    }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { let mut d = [1, 2, 3, 4, 5]; assert_eq!(reverse_segments(&mut d, 3), 8); assert_eq!(d, [3, 2, 1, 5, 4]); }\n"
                ),
                "_oracle_gold": (
                    "fn reverse_segments(nums: &mut [i32], sz: usize) -> i32 {\n"
                    "    let mut acc = 0;\n"
                    "    for blk in nums.chunks_mut(sz) {\n"
                    "        blk.reverse();\n"
                    "        acc += blk[0];\n"
                    "    }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { let mut d = [1, 2, 3, 4, 5]; assert_eq!(reverse_segments(&mut d, 3), 8); assert_eq!(d, [3, 2, 1, 5, 4]); }\n"
                ),
            },
            # --- Family 1.3: v17_vec_split_off_multi ---
            {
                "id": "v17_c1_f03_split_off_d1",
                "family": "v17_vec_split_off_multi",
                "buggy": (
                    "fn cleave_tail(xs: &mut Vec<i32>, at: usize) -> (Vec<i32>, usize) {\n"
                    "    let tail: Vec<i32> = xs[at..];\n"
                    "    (tail, xs.len())\n"
                    "}\n"
                    "fn main() { let mut a = vec![1, 2, 3, 4]; assert_eq!(cleave_tail(&mut a, 2), (vec![3, 4], 2)); let mut b = vec![9, 8, 7]; assert_eq!(cleave_tail(&mut b, 1), (vec![8, 7], 1)); }\n"
                ),
                "_oracle_gold": (
                    "fn cleave_tail(xs: &mut Vec<i32>, at: usize) -> (Vec<i32>, usize) {\n"
                    "    let tail: Vec<i32> = xs.split_off(at);\n"
                    "    (tail, xs.len())\n"
                    "}\n"
                    "fn main() { let mut a = vec![1, 2, 3, 4]; assert_eq!(cleave_tail(&mut a, 2), (vec![3, 4], 2)); let mut b = vec![9, 8, 7]; assert_eq!(cleave_tail(&mut b, 1), (vec![8, 7], 1)); }\n"
                ),
            },
            {
                "id": "v17_c1_f03_split_off_d2",
                "family": "v17_vec_split_off_multi",
                "buggy": (
                    "struct SpillQ { queue: Vec<String>, spills: usize }\n"
                    "impl SpillQ {\n"
                    "    fn spill(&mut self, keep: usize) -> Vec<String> {\n"
                    "        self.spills += 1;\n"
                    "        let rest: Vec<String> = self.queue[keep..];\n"
                    "        rest\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = SpillQ { queue: vec![\"a\".into(), \"b\".into(), \"c\".into(), \"d\".into()], spills: 0 }; assert_eq!(q.spill(2), vec![\"c\", \"d\"]); assert_eq!(q.queue, vec![\"a\", \"b\"]); assert_eq!(q.spill(1), vec![\"b\"]); assert_eq!(q.spills, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct SpillQ { queue: Vec<String>, spills: usize }\n"
                    "impl SpillQ {\n"
                    "    fn spill(&mut self, keep: usize) -> Vec<String> {\n"
                    "        self.spills += 1;\n"
                    "        let rest: Vec<String> = self.queue.split_off(keep);\n"
                    "        rest\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = SpillQ { queue: vec![\"a\".into(), \"b\".into(), \"c\".into(), \"d\".into()], spills: 0 }; assert_eq!(q.spill(2), vec![\"c\", \"d\"]); assert_eq!(q.queue, vec![\"a\", \"b\"]); assert_eq!(q.spill(1), vec![\"b\"]); assert_eq!(q.spills, 2); }\n"
                ),
            },
            {
                "id": "v17_c1_f03_split_off_d3",
                "family": "v17_vec_split_off_multi",
                "buggy": (
                    "fn split_half(nums: &mut Vec<u32>, bias: usize) -> (usize, Vec<u32>) {\n"
                    "    let cut = (nums.len() / 2).min(nums.len().saturating_sub(bias));\n"
                    "    let hi: Vec<u32> = nums[cut..];\n"
                    "    (nums.len(), hi)\n"
                    "}\n"
                    "fn main() { let mut v1 = vec![2, 4, 6, 8]; assert_eq!(split_half(&mut v1, 0), (2, vec![6, 8])); let mut v2 = vec![1, 3, 5, 7, 9]; assert_eq!(split_half(&mut v2, 1), (2, vec![5, 7, 9])); }\n"
                ),
                "_oracle_gold": (
                    "fn split_half(nums: &mut Vec<u32>, bias: usize) -> (usize, Vec<u32>) {\n"
                    "    let cut = (nums.len() / 2).min(nums.len().saturating_sub(bias));\n"
                    "    let hi: Vec<u32> = nums.split_off(cut);\n"
                    "    (nums.len(), hi)\n"
                    "}\n"
                    "fn main() { let mut v1 = vec![2, 4, 6, 8]; assert_eq!(split_half(&mut v1, 0), (2, vec![6, 8])); let mut v2 = vec![1, 3, 5, 7, 9]; assert_eq!(split_half(&mut v2, 1), (2, vec![5, 7, 9])); }\n"
                ),
            },
            # --- Family 1.4: v17_slice_rotate_left_multi ---
            {
                "id": "v17_c1_f04_rotate_left_d1",
                "family": "v17_slice_rotate_left_multi",
                "buggy": (
                    "fn roll_left(xs: &mut [i32], k: usize) -> i32 {\n"
                    "    if !xs.is_empty() { xs.rotate(k % xs.len()); }\n"
                    "    xs[0]\n"
                    "}\n"
                    "fn main() { let mut a = [1, 2, 3, 4, 5]; assert_eq!(roll_left(&mut a, 2), 3); assert_eq!(a, [3, 4, 5, 1, 2]); assert_eq!(roll_left(&mut a, 1), 4); }\n"
                ),
                "_oracle_gold": (
                    "fn roll_left(xs: &mut [i32], k: usize) -> i32 {\n"
                    "    if !xs.is_empty() { xs.rotate_left(k % xs.len()); }\n"
                    "    xs[0]\n"
                    "}\n"
                    "fn main() { let mut a = [1, 2, 3, 4, 5]; assert_eq!(roll_left(&mut a, 2), 3); assert_eq!(a, [3, 4, 5, 1, 2]); assert_eq!(roll_left(&mut a, 1), 4); }\n"
                ),
            },
            {
                "id": "v17_c1_f04_rotate_left_d2",
                "family": "v17_slice_rotate_left_multi",
                "buggy": (
                    "struct Rotor { ring: Vec<u8> }\n"
                    "impl Rotor {\n"
                    "    fn step(&mut self, by: usize) -> u8 {\n"
                    "        let n = self.ring.len();\n"
                    "        self.ring.rotate(by % n);\n"
                    "        self.ring[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Rotor { ring: vec![5, 10, 15, 20] }; assert_eq!(r.step(1), 10); assert_eq!(r.step(2), 20); }\n"
                ),
                "_oracle_gold": (
                    "struct Rotor { ring: Vec<u8> }\n"
                    "impl Rotor {\n"
                    "    fn step(&mut self, by: usize) -> u8 {\n"
                    "        let n = self.ring.len();\n"
                    "        self.ring.rotate_left(by % n);\n"
                    "        self.ring[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Rotor { ring: vec![5, 10, 15, 20] }; assert_eq!(r.step(1), 10); assert_eq!(r.step(2), 20); }\n"
                ),
            },
            {
                "id": "v17_c1_f04_rotate_left_d3",
                "family": "v17_slice_rotate_left_multi",
                "buggy": (
                    "fn cycle_slice<T>(buf: &mut [T], shift: usize) {\n"
                    "    buf.rotate(shift);\n"
                    "}\n"
                    "fn main() { let mut c = ['a', 'b', 'c', 'd']; cycle_slice(&mut c, 3); assert_eq!(c, ['d', 'a', 'b', 'c']); cycle_slice(&mut c, 2); assert_eq!(c, ['b', 'c', 'd', 'a']); }\n"
                ),
                "_oracle_gold": (
                    "fn cycle_slice<T>(buf: &mut [T], shift: usize) {\n"
                    "    buf.rotate_left(shift);\n"
                    "}\n"
                    "fn main() { let mut c = ['a', 'b', 'c', 'd']; cycle_slice(&mut c, 3); assert_eq!(c, ['d', 'a', 'b', 'c']); cycle_slice(&mut c, 2); assert_eq!(c, ['b', 'c', 'd', 'a']); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v17_c1_f01_swap_gen_gv1",
                "family": "v17_slice_swap_generic_t",
                "buggy": (
                    "struct Rack<T> { slots: Vec<T>, swaps: u32 }\n"
                    "impl<T> Rack<T> {\n"
                    "    fn exchange(&mut self, a: usize, b: usize) {\n"
                    "        let s = self.slots[a];\n"
                    "        self.slots[a] = self.slots[b];\n"
                    "        self.slots[b] = s;\n"
                    "        self.swaps += 1;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Cell(u32); let mut r = Rack { slots: vec![Cell(10), Cell(20), Cell(30)], swaps: 0 }; r.exchange(0, 2); assert_eq!(r.slots[0].0, 30); assert_eq!(r.swaps, 1); r.exchange(1, 2); assert_eq!(r.slots[1].0, 10); }\n"
                ),
                "_oracle_gold": (
                    "struct Rack<T> { slots: Vec<T>, swaps: u32 }\n"
                    "impl<T> Rack<T> {\n"
                    "    fn exchange(&mut self, a: usize, b: usize) {\n"
                    "        self.slots.swap(a, b);\n"
                    "        self.swaps += 1;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Cell(u32); let mut r = Rack { slots: vec![Cell(10), Cell(20), Cell(30)], swaps: 0 }; r.exchange(0, 2); assert_eq!(r.slots[0].0, 30); assert_eq!(r.swaps, 1); r.exchange(1, 2); assert_eq!(r.slots[1].0, 10); }\n"
                ),
            },
            {
                "id": "v17_c1_f01_swap_gen_gv2",
                "family": "v17_slice_swap_generic_t",
                "buggy": (
                    "fn flip_in_place<T>(xs: &mut [T]) {\n"
                    "    let mut lo = 0;\n"
                    "    let mut hi = xs.len() - 1;\n"
                    "    while lo < hi {\n"
                    "        let t = xs[lo]; xs[lo] = xs[hi]; xs[hi] = t;\n"
                    "        lo += 1; hi -= 1;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct P(i32); let mut v = vec![P(1), P(2), P(3), P(4)]; flip_in_place(&mut v); assert_eq!(v[0].0, 4); assert_eq!(v[3].0, 1); }\n"
                ),
                "_oracle_gold": (
                    "fn flip_in_place<T>(xs: &mut [T]) {\n"
                    "    let mut lo = 0;\n"
                    "    let mut hi = xs.len() - 1;\n"
                    "    while lo < hi {\n"
                    "        xs.swap(lo, hi);\n"
                    "        lo += 1; hi -= 1;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct P(i32); let mut v = vec![P(1), P(2), P(3), P(4)]; flip_in_place(&mut v); assert_eq!(v[0].0, 4); assert_eq!(v[3].0, 1); }\n"
                ),
            },
            {
                "id": "v17_c1_f02_chunks_odd_gv1",
                "family": "v17_slice_chunks_mut_odd",
                "buggy": (
                    "struct WaveBuf { samples: Vec<i32>, stride: usize }\n"
                    "impl WaveBuf {\n"
                    "    fn scale_heads(&mut self, k: i32) -> i32 {\n"
                    "        let mut sum = 0;\n"
                    "        for fr in self.samples.chunks(self.stride) { fr[0] *= k; sum += fr[0]; }\n"
                    "        sum\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = WaveBuf { samples: vec![2, 3, 4, 5, 6], stride: 2 }; assert_eq!(w.scale_heads(3), 36); assert_eq!(w.samples, vec![6, 3, 12, 5, 18]); }\n"
                ),
                "_oracle_gold": (
                    "struct WaveBuf { samples: Vec<i32>, stride: usize }\n"
                    "impl WaveBuf {\n"
                    "    fn scale_heads(&mut self, k: i32) -> i32 {\n"
                    "        let mut sum = 0;\n"
                    "        for fr in self.samples.chunks_mut(self.stride) { fr[0] *= k; sum += fr[0]; }\n"
                    "        sum\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = WaveBuf { samples: vec![2, 3, 4, 5, 6], stride: 2 }; assert_eq!(w.scale_heads(3), 36); assert_eq!(w.samples, vec![6, 3, 12, 5, 18]); }\n"
                ),
            },
            {
                "id": "v17_c1_f02_chunks_odd_gv2",
                "family": "v17_slice_chunks_mut_odd",
                "buggy": (
                    "fn sort_windows(vals: &mut [i32], sz: usize) -> i32 {\n"
                    "    for w in vals.chunks(sz) { w.sort(); }\n"
                    "    vals[0] + vals[vals.len() - 1]\n"
                    "}\n"
                    "fn main() { let mut v = [9, 2, 8, 5, 1]; assert_eq!(sort_windows(&mut v, 3), 7); assert_eq!(v, [2, 8, 9, 1, 5]); }\n"
                ),
                "_oracle_gold": (
                    "fn sort_windows(vals: &mut [i32], sz: usize) -> i32 {\n"
                    "    for w in vals.chunks_mut(sz) { w.sort(); }\n"
                    "    vals[0] + vals[vals.len() - 1]\n"
                    "}\n"
                    "fn main() { let mut v = [9, 2, 8, 5, 1]; assert_eq!(sort_windows(&mut v, 3), 7); assert_eq!(v, [2, 8, 9, 1, 5]); }\n"
                ),
            },
            {
                "id": "v17_c1_f03_split_off_gv1",
                "family": "v17_vec_split_off_multi",
                "buggy": (
                    "struct RingCap { log: Vec<i32>, cap: usize, drops: usize }\n"
                    "impl RingCap {\n"
                    "    fn drop_excess(&mut self) -> Vec<i32> {\n"
                    "        if self.log.len() <= self.cap { return Vec::new(); }\n"
                    "        let over: Vec<i32> = self.log[self.cap..];\n"
                    "        self.drops += over.len();\n"
                    "        over\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = RingCap { log: vec![1, 2, 3, 4, 5], cap: 3, drops: 0 }; assert_eq!(r.drop_excess(), vec![4, 5]); assert_eq!(r.log, vec![1, 2, 3]); assert_eq!(r.drops, 2); assert_eq!(r.drop_excess(), Vec::<i32>::new()); }\n"
                ),
                "_oracle_gold": (
                    "struct RingCap { log: Vec<i32>, cap: usize, drops: usize }\n"
                    "impl RingCap {\n"
                    "    fn drop_excess(&mut self) -> Vec<i32> {\n"
                    "        if self.log.len() <= self.cap { return Vec::new(); }\n"
                    "        let over: Vec<i32> = self.log.split_off(self.cap);\n"
                    "        self.drops += over.len();\n"
                    "        over\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = RingCap { log: vec![1, 2, 3, 4, 5], cap: 3, drops: 0 }; assert_eq!(r.drop_excess(), vec![4, 5]); assert_eq!(r.log, vec![1, 2, 3]); assert_eq!(r.drops, 2); assert_eq!(r.drop_excess(), Vec::<i32>::new()); }\n"
                ),
            },
            {
                "id": "v17_c1_f03_split_off_gv2",
                "family": "v17_vec_split_off_multi",
                "buggy": (
                    "fn peel_back(buf: &mut Vec<u8>, idx: usize) -> (u8, u8) {\n"
                    "    let sfx: Vec<u8> = buf[idx..];\n"
                    "    (buf.iter().sum(), sfx.iter().sum())\n"
                    "}\n"
                    "fn main() { let mut a = vec![2, 3, 9, 1]; assert_eq!(peel_back(&mut a, 2), (5, 10)); let mut b = vec![4, 6, 8]; assert_eq!(peel_back(&mut b, 1), (4, 14)); }\n"
                ),
                "_oracle_gold": (
                    "fn peel_back(buf: &mut Vec<u8>, idx: usize) -> (u8, u8) {\n"
                    "    let sfx: Vec<u8> = buf.split_off(idx);\n"
                    "    (buf.iter().sum(), sfx.iter().sum())\n"
                    "}\n"
                    "fn main() { let mut a = vec![2, 3, 9, 1]; assert_eq!(peel_back(&mut a, 2), (5, 10)); let mut b = vec![4, 6, 8]; assert_eq!(peel_back(&mut b, 1), (4, 14)); }\n"
                ),
            },
            {
                "id": "v17_c1_f04_rotate_left_gv1",
                "family": "v17_slice_rotate_left_multi",
                "buggy": (
                    "struct DialWheel { nums: Vec<i32>, stride: usize, turns: u32 }\n"
                    "impl DialWheel {\n"
                    "    fn spin(&mut self) -> i32 {\n"
                    "        self.nums.rotate(self.stride);\n"
                    "        self.turns += 1;\n"
                    "        self.nums[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = DialWheel { nums: vec![4, 8, 12, 16], stride: 1, turns: 0 }; assert_eq!(d.spin(), 8); assert_eq!(d.spin(), 12); assert_eq!(d.turns, 2); }\n"
                ),
                "_oracle_gold": (
                    "struct DialWheel { nums: Vec<i32>, stride: usize, turns: u32 }\n"
                    "impl DialWheel {\n"
                    "    fn spin(&mut self) -> i32 {\n"
                    "        self.nums.rotate_left(self.stride);\n"
                    "        self.turns += 1;\n"
                    "        self.nums[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = DialWheel { nums: vec![4, 8, 12, 16], stride: 1, turns: 0 }; assert_eq!(d.spin(), 8); assert_eq!(d.spin(), 12); assert_eq!(d.turns, 2); }\n"
                ),
            },
            {
                "id": "v17_c1_f04_rotate_left_gv2",
                "family": "v17_slice_rotate_left_multi",
                "buggy": (
                    "fn align_min(xs: &mut [i32]) -> usize {\n"
                    "    let pos = xs.iter().enumerate().min_by_key(|&(_, v)| v).unwrap().0;\n"
                    "    xs.rotate(pos);\n"
                    "    pos\n"
                    "}\n"
                    "fn main() { let mut a = [7, 9, 2, 5]; assert_eq!(align_min(&mut a), 2); assert_eq!(a, [2, 5, 7, 9]); let mut b = [8, 3, 6]; assert_eq!(align_min(&mut b), 1); assert_eq!(b, [3, 6, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn align_min(xs: &mut [i32]) -> usize {\n"
                    "    let pos = xs.iter().enumerate().min_by_key(|&(_, v)| v).unwrap().0;\n"
                    "    xs.rotate_left(pos);\n"
                    "    pos\n"
                    "}\n"
                    "fn main() { let mut a = [7, 9, 2, 5]; assert_eq!(align_min(&mut a), 2); assert_eq!(a, [2, 5, 7, 9]); let mut b = [8, 3, 6]; assert_eq!(align_min(&mut b), 1); assert_eq!(b, [3, 6, 8]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v17_c1_f01_swap_gen_t1",
                "family": "v17_slice_swap_generic_t",
                "buggy": (
                    "mod swap_mod {\n"
                    "    pub struct Tray<T> { elems: Vec<T> }\n"
                    "    impl<T> Tray<T> {\n"
                    "        pub fn new(elems: Vec<T>) -> Self { Self { elems } }\n"
                    "        pub fn switch(&mut self, p: usize, q: usize) {\n"
                    "            let hold = self.elems[p];\n"
                    "            self.elems[p] = self.elems[q];\n"
                    "            self.elems[q] = hold;\n"
                    "        }\n"
                    "        pub fn at(&self, i: usize) -> &T { &self.elems[i] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct NonCopy(u32); let mut t = swap_mod::Tray::new(vec![NonCopy(11), NonCopy(22), NonCopy(33)]); t.switch(0, 2); assert_eq!(t.at(0).0, 33); assert_eq!(t.at(2).0, 11); }\n"
                ),
                "_oracle_gold": (
                    "mod swap_mod {\n"
                    "    pub struct Tray<T> { elems: Vec<T> }\n"
                    "    impl<T> Tray<T> {\n"
                    "        pub fn new(elems: Vec<T>) -> Self { Self { elems } }\n"
                    "        pub fn switch(&mut self, p: usize, q: usize) {\n"
                    "            self.elems.swap(p, q);\n"
                    "        }\n"
                    "        pub fn at(&self, i: usize) -> &T { &self.elems[i] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct NonCopy(u32); let mut t = swap_mod::Tray::new(vec![NonCopy(11), NonCopy(22), NonCopy(33)]); t.switch(0, 2); assert_eq!(t.at(0).0, 33); assert_eq!(t.at(2).0, 11); }\n"
                ),
            },
            {
                "id": "v17_c1_f01_swap_gen_t2",
                "family": "v17_slice_swap_generic_t",
                "buggy": (
                    "struct Lineup<T> { list: Vec<T>, pivot: usize }\n"
                    "impl<T> Lineup<T> {\n"
                    "    fn promote_pivot(&mut self) {\n"
                    "        let p = self.pivot;\n"
                    "        let first = self.list[0];\n"
                    "        self.list[0] = self.list[p];\n"
                    "        self.list[p] = first;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Badge(&'static str); let mut l = Lineup { list: vec![Badge(\"a\"), Badge(\"b\"), Badge(\"c\")], pivot: 2 }; l.promote_pivot(); assert_eq!(l.list[0].0, \"c\"); assert_eq!(l.list[2].0, \"a\"); }\n"
                ),
                "_oracle_gold": (
                    "struct Lineup<T> { list: Vec<T>, pivot: usize }\n"
                    "impl<T> Lineup<T> {\n"
                    "    fn promote_pivot(&mut self) {\n"
                    "        let p = self.pivot;\n"
                    "        self.list.swap(0, p);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct Badge(&'static str); let mut l = Lineup { list: vec![Badge(\"a\"), Badge(\"b\"), Badge(\"c\")], pivot: 2 }; l.promote_pivot(); assert_eq!(l.list[0].0, \"c\"); assert_eq!(l.list[2].0, \"a\"); }\n"
                ),
            },
            {
                "id": "v17_c1_f02_chunks_odd_t1",
                "family": "v17_slice_chunks_mut_odd",
                "buggy": (
                    "mod tile_ops {\n"
                    "    pub struct Strip { cells: Vec<i32>, width: usize }\n"
                    "    impl Strip {\n"
                    "        pub fn new(cells: Vec<i32>, width: usize) -> Self { Self { cells, width } }\n"
                    "        pub fn inc_heads(&mut self, d: i32) {\n"
                    "            for row in self.cells.chunks(self.width) { row[0] += d; }\n"
                    "        }\n"
                    "        pub fn as_slice(&self) -> &[i32] { &self.cells }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = tile_ops::Strip::new(vec![1, 2, 3, 4, 5], 2); s.inc_heads(10); assert_eq!(s.as_slice(), &[11, 2, 13, 4, 15]); }\n"
                ),
                "_oracle_gold": (
                    "mod tile_ops {\n"
                    "    pub struct Strip { cells: Vec<i32>, width: usize }\n"
                    "    impl Strip {\n"
                    "        pub fn new(cells: Vec<i32>, width: usize) -> Self { Self { cells, width } }\n"
                    "        pub fn inc_heads(&mut self, d: i32) {\n"
                    "            for row in self.cells.chunks_mut(self.width) { row[0] += d; }\n"
                    "        }\n"
                    "        pub fn as_slice(&self) -> &[i32] { &self.cells }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = tile_ops::Strip::new(vec![1, 2, 3, 4, 5], 2); s.inc_heads(10); assert_eq!(s.as_slice(), &[11, 2, 13, 4, 15]); }\n"
                ),
            },
            {
                "id": "v17_c1_f02_chunks_odd_t2",
                "family": "v17_slice_chunks_mut_odd",
                "buggy": (
                    "struct FrameMask { bytes: Vec<u8>, span: usize }\n"
                    "impl FrameMask {\n"
                    "    fn xor_heads(&mut self, mask: u8) -> usize {\n"
                    "        let mut count = 0;\n"
                    "        for pkt in self.bytes.chunks(self.span) {\n"
                    "            pkt[0] ^= mask;\n"
                    "            count += 1;\n"
                    "        }\n"
                    "        count\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut f = FrameMask { bytes: vec![1, 2, 3, 4, 5], span: 2 }; assert_eq!(f.xor_heads(0x0f), 3); assert_eq!(f.bytes, vec![14, 2, 12, 4, 10]); }\n"
                ),
                "_oracle_gold": (
                    "struct FrameMask { bytes: Vec<u8>, span: usize }\n"
                    "impl FrameMask {\n"
                    "    fn xor_heads(&mut self, mask: u8) -> usize {\n"
                    "        let mut count = 0;\n"
                    "        for pkt in self.bytes.chunks_mut(self.span) {\n"
                    "            pkt[0] ^= mask;\n"
                    "            count += 1;\n"
                    "        }\n"
                    "        count\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut f = FrameMask { bytes: vec![1, 2, 3, 4, 5], span: 2 }; assert_eq!(f.xor_heads(0x0f), 3); assert_eq!(f.bytes, vec![14, 2, 12, 4, 10]); }\n"
                ),
            },
            {
                "id": "v17_c1_f03_split_off_t1",
                "family": "v17_vec_split_off_multi",
                "buggy": (
                    "mod part_vec {\n"
                    "    pub struct Bucket { vals: Vec<i32> }\n"
                    "    impl Bucket {\n"
                    "        pub fn new(vals: Vec<i32>) -> Self { Self { vals } }\n"
                    "        pub fn split_tail(&mut self, cut: usize) -> Vec<i32> {\n"
                    "            let rhs: Vec<i32> = self.vals[cut..];\n"
                    "            rhs\n"
                    "        }\n"
                    "        pub fn rem(&self) -> &[i32] { &self.vals }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = part_vec::Bucket::new(vec![5, 6, 7, 8, 9]); assert_eq!(b.split_tail(3), vec![8, 9]); assert_eq!(b.rem(), &[5, 6, 7]); assert_eq!(b.split_tail(1), vec![6, 7]); assert_eq!(b.rem(), &[5]); }\n"
                ),
                "_oracle_gold": (
                    "mod part_vec {\n"
                    "    pub struct Bucket { vals: Vec<i32> }\n"
                    "    impl Bucket {\n"
                    "        pub fn new(vals: Vec<i32>) -> Self { Self { vals } }\n"
                    "        pub fn split_tail(&mut self, cut: usize) -> Vec<i32> {\n"
                    "            let rhs: Vec<i32> = self.vals.split_off(cut);\n"
                    "            rhs\n"
                    "        }\n"
                    "        pub fn rem(&self) -> &[i32] { &self.vals }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = part_vec::Bucket::new(vec![5, 6, 7, 8, 9]); assert_eq!(b.split_tail(3), vec![8, 9]); assert_eq!(b.rem(), &[5, 6, 7]); assert_eq!(b.split_tail(1), vec![6, 7]); assert_eq!(b.rem(), &[5]); }\n"
                ),
            },
            {
                "id": "v17_c1_f03_split_off_t2",
                "family": "v17_vec_split_off_multi",
                "buggy": (
                    "struct TaskQueue { jobs: Vec<String> }\n"
                    "impl TaskQueue {\n"
                    "    fn offload_at(&mut self, idx: usize) -> (Vec<String>, usize) {\n"
                    "        let extra: Vec<String> = self.jobs[idx..];\n"
                    "        (extra, self.jobs.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = TaskQueue { jobs: vec![\"a\".into(), \"b\".into(), \"c\".into(), \"d\".into()] }; assert_eq!(q.offload_at(2), (vec![\"c\".into(), \"d\".into()], 2)); assert_eq!(q.offload_at(1), (vec![\"b\".into()], 1)); }\n"
                ),
                "_oracle_gold": (
                    "struct TaskQueue { jobs: Vec<String> }\n"
                    "impl TaskQueue {\n"
                    "    fn offload_at(&mut self, idx: usize) -> (Vec<String>, usize) {\n"
                    "        let extra: Vec<String> = self.jobs.split_off(idx);\n"
                    "        (extra, self.jobs.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = TaskQueue { jobs: vec![\"a\".into(), \"b\".into(), \"c\".into(), \"d\".into()] }; assert_eq!(q.offload_at(2), (vec![\"c\".into(), \"d\".into()], 2)); assert_eq!(q.offload_at(1), (vec![\"b\".into()], 1)); }\n"
                ),
            },
            {
                "id": "v17_c1_f04_rotate_left_t1",
                "family": "v17_slice_rotate_left_multi",
                "buggy": (
                    "mod spin_ring {\n"
                    "    pub struct Ring { nums: Vec<u32>, steps: usize }\n"
                    "    impl Ring {\n"
                    "        pub fn new(nums: Vec<u32>) -> Self { Self { nums, steps: 0 } }\n"
                    "        pub fn turn(&mut self, k: usize) { self.nums.rotate(k); self.steps += k; }\n"
                    "        pub fn state(&self) -> (u32, usize) { (self.nums[0], self.steps) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = spin_ring::Ring::new(vec![10, 20, 30, 40]); r.turn(1); assert_eq!(r.state(), (20, 1)); r.turn(2); assert_eq!(r.state(), (40, 3)); }\n"
                ),
                "_oracle_gold": (
                    "mod spin_ring {\n"
                    "    pub struct Ring { nums: Vec<u32>, steps: usize }\n"
                    "    impl Ring {\n"
                    "        pub fn new(nums: Vec<u32>) -> Self { Self { nums, steps: 0 } }\n"
                    "        pub fn turn(&mut self, k: usize) { self.nums.rotate_left(k); self.steps += k; }\n"
                    "        pub fn state(&self) -> (u32, usize) { (self.nums[0], self.steps) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = spin_ring::Ring::new(vec![10, 20, 30, 40]); r.turn(1); assert_eq!(r.state(), (20, 1)); r.turn(2); assert_eq!(r.state(), (40, 3)); }\n"
                ),
            },
            {
                "id": "v17_c1_f04_rotate_left_t2",
                "family": "v17_slice_rotate_left_multi",
                "buggy": (
                    "struct Carousel { vals: Vec<i32> }\n"
                    "impl Carousel {\n"
                    "    fn advance_and_ends(&mut self, k: usize) -> (i32, i32) {\n"
                    "        self.vals.rotate(k);\n"
                    "        (self.vals[0], *self.vals.last().unwrap())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = Carousel { vals: vec![3, 6, 9, 12] }; assert_eq!(c.advance_and_ends(1), (6, 3)); assert_eq!(c.advance_and_ends(2), (12, 9)); }\n"
                ),
                "_oracle_gold": (
                    "struct Carousel { vals: Vec<i32> }\n"
                    "impl Carousel {\n"
                    "    fn advance_and_ends(&mut self, k: usize) -> (i32, i32) {\n"
                    "        self.vals.rotate_left(k);\n"
                    "        (self.vals[0], *self.vals.last().unwrap())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut c = Carousel { vals: vec![3, 6, 9, 12] }; assert_eq!(c.advance_and_ends(1), (6, 3)); assert_eq!(c.advance_and_ends(2), (12, 9)); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 2: Move Closures, Slice Join, Result::unwrap_or_else & str::as_bytes
    # =========================================================================
    2: {
        "discover": [
            # --- Family 2.1: v17_closure_move_multi ---
            {
                "id": "v17_c2_f05_move_clos_d1",
                "family": "v17_closure_move_multi",
                "buggy": (
                    "fn make_adder(bias: i32, scale: i32) -> impl Fn(i32) -> i32 {\n"
                    "    let offset = bias * scale;\n"
                    "    |x| x + offset\n"
                    "}\n"
                    "fn main() { let f = make_adder(3, 4); assert_eq!(f(2), 14); assert_eq!(f(-2), 10); }\n"
                ),
                "_oracle_gold": (
                    "fn make_adder(bias: i32, scale: i32) -> impl Fn(i32) -> i32 {\n"
                    "    let offset = bias * scale;\n"
                    "    move |x| x + offset\n"
                    "}\n"
                    "fn main() { let f = make_adder(3, 4); assert_eq!(f(2), 14); assert_eq!(f(-2), 10); }\n"
                ),
            },
            {
                "id": "v17_c2_f05_move_clos_d2",
                "family": "v17_closure_move_multi",
                "buggy": (
                    "fn make_band(lo: i32, hi: i32) -> Box<dyn Fn(i32) -> bool> {\n"
                    "    let span = (lo, hi);\n"
                    "    Box::new(|v| v >= span.0 && v <= span.1)\n"
                    "}\n"
                    "fn main() { let b = make_band(2, 6); assert!(b(4)); assert!(!b(9)); }\n"
                ),
                "_oracle_gold": (
                    "fn make_band(lo: i32, hi: i32) -> Box<dyn Fn(i32) -> bool> {\n"
                    "    let span = (lo, hi);\n"
                    "    Box::new(move |v| v >= span.0 && v <= span.1)\n"
                    "}\n"
                    "fn main() { let b = make_band(2, 6); assert!(b(4)); assert!(!b(9)); }\n"
                ),
            },
            {
                "id": "v17_c2_f05_move_clos_d3",
                "family": "v17_closure_move_multi",
                "buggy": (
                    "fn make_tagger(pfx: String, sep: char) -> impl Fn(&str) -> String {\n"
                    "    |s| format!(\"{}{}{}\", pfx, sep, s)\n"
                    "}\n"
                    "fn main() { let t = make_tagger(\"id\".into(), ':'); assert_eq!(t(\"a\"), \"id:a\"); assert_eq!(t(\"z\"), \"id:z\"); }\n"
                ),
                "_oracle_gold": (
                    "fn make_tagger(pfx: String, sep: char) -> impl Fn(&str) -> String {\n"
                    "    move |s| format!(\"{}{}{}\", pfx, sep, s)\n"
                    "}\n"
                    "fn main() { let t = make_tagger(\"id\".into(), ':'); assert_eq!(t(\"a\"), \"id:a\"); assert_eq!(t(\"z\"), \"id:z\"); }\n"
                ),
            },
            # --- Family 2.2: v17_slice_join_multi ---
            {
                "id": "v17_c2_f06_slice_join_d1",
                "family": "v17_slice_join_multi",
                "buggy": (
                    "fn glue_words(parts: &[&str], sep: &str) -> String {\n"
                    "    parts.concat(sep)\n"
                    "}\n"
                    "fn main() { assert_eq!(glue_words(&[\"a\", \"b\", \"c\"], \"-\"), \"a-b-c\"); assert_eq!(glue_words(&[\"x\", \"y\"], \"::\"), \"x::y\"); }\n"
                ),
                "_oracle_gold": (
                    "fn glue_words(parts: &[&str], sep: &str) -> String {\n"
                    "    parts.join(sep)\n"
                    "}\n"
                    "fn main() { assert_eq!(glue_words(&[\"a\", \"b\", \"c\"], \"-\"), \"a-b-c\"); assert_eq!(glue_words(&[\"x\", \"y\"], \"::\"), \"x::y\"); }\n"
                ),
            },
            {
                "id": "v17_c2_f06_slice_join_d2",
                "family": "v17_slice_join_multi",
                "buggy": (
                    "struct PathParts<'a> { segs: Vec<&'a str> }\n"
                    "impl<'a> PathParts<'a> {\n"
                    "    fn render(&self, sep: &str) -> String { self.segs.concat(sep) }\n"
                    "}\n"
                    "fn main() { let p = PathParts { segs: vec![\"usr\", \"local\", \"bin\"] }; assert_eq!(p.render(\"/\"), \"usr/local/bin\"); assert_eq!(p.render(\".\"), \"usr.local.bin\"); }\n"
                ),
                "_oracle_gold": (
                    "struct PathParts<'a> { segs: Vec<&'a str> }\n"
                    "impl<'a> PathParts<'a> {\n"
                    "    fn render(&self, sep: &str) -> String { self.segs.join(sep) }\n"
                    "}\n"
                    "fn main() { let p = PathParts { segs: vec![\"usr\", \"local\", \"bin\"] }; assert_eq!(p.render(\"/\"), \"usr/local/bin\"); assert_eq!(p.render(\".\"), \"usr.local.bin\"); }\n"
                ),
            },
            {
                "id": "v17_c2_f06_slice_join_d3",
                "family": "v17_slice_join_multi",
                "buggy": (
                    "fn non_empty_csv(items: &[&str], delim: &str) -> (String, usize) {\n"
                    "    let kept: Vec<&str> = items.iter().copied().filter(|s| !s.is_empty()).collect();\n"
                    "    (kept.concat(delim), kept.len())\n"
                    "}\n"
                    "fn main() { assert_eq!(non_empty_csv(&[\"a\", \"\", \"b\"], \",\"), (\"a,b\".into(), 2)); assert_eq!(non_empty_csv(&[\"k\", \"m\"], \"|\"), (\"k|m\".into(), 2)); }\n"
                ),
                "_oracle_gold": (
                    "fn non_empty_csv(items: &[&str], delim: &str) -> (String, usize) {\n"
                    "    let kept: Vec<&str> = items.iter().copied().filter(|s| !s.is_empty()).collect();\n"
                    "    (kept.join(delim), kept.len())\n"
                    "}\n"
                    "fn main() { assert_eq!(non_empty_csv(&[\"a\", \"\", \"b\"], \",\"), (\"a,b\".into(), 2)); assert_eq!(non_empty_csv(&[\"k\", \"m\"], \"|\"), (\"k|m\".into(), 2)); }\n"
                ),
            },
            # --- Family 2.3: v17_result_unwrap_or_else_multi ---
            {
                "id": "v17_c2_f07_unwrap_else_d1",
                "family": "v17_result_unwrap_or_else_multi",
                "buggy": (
                    "fn parse_or_size(s: &str, bonus: usize) -> usize {\n"
                    "    s.parse::<usize>().unwrap_or(|_| s.len() + bonus)\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_or_size(\"42\", 1), 42); assert_eq!(parse_or_size(\"abc\", 2), 5); assert_eq!(parse_or_size(\"hello\", 3), 8); }\n"
                ),
                "_oracle_gold": (
                    "fn parse_or_size(s: &str, bonus: usize) -> usize {\n"
                    "    s.parse::<usize>().unwrap_or_else(|_| s.len() + bonus)\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_or_size(\"42\", 1), 42); assert_eq!(parse_or_size(\"abc\", 2), 5); assert_eq!(parse_or_size(\"hello\", 3), 8); }\n"
                ),
            },
            {
                "id": "v17_c2_f07_unwrap_else_d2",
                "family": "v17_result_unwrap_or_else_multi",
                "buggy": (
                    "fn negate_err(r: Result<i32, i32>, shift: i32) -> i32 {\n"
                    "    r.unwrap_or(|e| shift - e)\n"
                    "}\n"
                    "fn main() { assert_eq!(negate_err(Ok(5), 10), 5); assert_eq!(negate_err(Err(7), 10), 3); assert_eq!(negate_err(Err(12), 10), -2); }\n"
                ),
                "_oracle_gold": (
                    "fn negate_err(r: Result<i32, i32>, shift: i32) -> i32 {\n"
                    "    r.unwrap_or_else(|e| shift - e)\n"
                    "}\n"
                    "fn main() { assert_eq!(negate_err(Ok(5), 10), 5); assert_eq!(negate_err(Err(7), 10), 3); assert_eq!(negate_err(Err(12), 10), -2); }\n"
                ),
            },
            {
                "id": "v17_c2_f07_unwrap_else_d3",
                "family": "v17_result_unwrap_or_else_multi",
                "buggy": (
                    "struct NumDec { bias: i32, mult: i32 }\n"
                    "impl NumDec {\n"
                    "    fn decode(&self, raw: &str) -> i32 {\n"
                    "        raw.parse::<i32>().unwrap_or(|_| self.bias + self.mult * raw.len() as i32)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = NumDec { bias: 10, mult: 2 }; assert_eq!(d.decode(\"9\"), 9); assert_eq!(d.decode(\"xy\"), 14); assert_eq!(d.decode(\"abcd\"), 18); }\n"
                ),
                "_oracle_gold": (
                    "struct NumDec { bias: i32, mult: i32 }\n"
                    "impl NumDec {\n"
                    "    fn decode(&self, raw: &str) -> i32 {\n"
                    "        raw.parse::<i32>().unwrap_or_else(|_| self.bias + self.mult * raw.len() as i32)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = NumDec { bias: 10, mult: 2 }; assert_eq!(d.decode(\"9\"), 9); assert_eq!(d.decode(\"xy\"), 14); assert_eq!(d.decode(\"abcd\"), 18); }\n"
                ),
            },
            # --- Family 2.4: v17_str_as_bytes_multi ---
            {
                "id": "v17_c2_f08_as_bytes_d1",
                "family": "v17_str_as_bytes_multi",
                "buggy": (
                    "fn byte_at(s: &str, idx: usize) -> Option<u8> {\n"
                    "    if idx < s.len() { Some(s[idx]) } else { None }\n"
                    "}\n"
                    "fn main() { assert_eq!(byte_at(\"ABC\", 0), Some(b'A')); assert_eq!(byte_at(\"ABC\", 2), Some(b'C')); assert_eq!(byte_at(\"ABC\", 5), None); }\n"
                ),
                "_oracle_gold": (
                    "fn byte_at(s: &str, idx: usize) -> Option<u8> {\n"
                    "    if idx < s.len() { Some(s.as_bytes()[idx]) } else { None }\n"
                    "}\n"
                    "fn main() { assert_eq!(byte_at(\"ABC\", 0), Some(b'A')); assert_eq!(byte_at(\"ABC\", 2), Some(b'C')); assert_eq!(byte_at(\"ABC\", 5), None); }\n"
                ),
            },
            {
                "id": "v17_c2_f08_as_bytes_d2",
                "family": "v17_str_as_bytes_multi",
                "buggy": (
                    "struct ByteView<'a> { text: &'a str }\n"
                    "impl<'a> ByteView<'a> {\n"
                    "    fn peek(&self, pos: usize) -> u8 { self.text[pos] }\n"
                    "}\n"
                    "fn main() { let v = ByteView { text: \"rust\" }; assert_eq!(v.peek(0), b'r'); assert_eq!(v.peek(3), b't'); }\n"
                ),
                "_oracle_gold": (
                    "struct ByteView<'a> { text: &'a str }\n"
                    "impl<'a> ByteView<'a> {\n"
                    "    fn peek(&self, pos: usize) -> u8 { self.text.as_bytes()[pos] }\n"
                    "}\n"
                    "fn main() { let v = ByteView { text: \"rust\" }; assert_eq!(v.peek(0), b'r'); assert_eq!(v.peek(3), b't'); }\n"
                ),
            },
            {
                "id": "v17_c2_f08_as_bytes_d3",
                "family": "v17_str_as_bytes_multi",
                "buggy": (
                    "fn ends_xor(s: &str, mask: u8) -> u8 {\n"
                    "    let n = s.len();\n"
                    "    (s[0] ^ s[n - 1]) ^ mask\n"
                    "}\n"
                    "fn main() { assert_eq!(ends_xor(\"AZ\", 1), (b'A' ^ b'Z') ^ 1); assert_eq!(ends_xor(\"09\", 3), (b'0' ^ b'9') ^ 3); }\n"
                ),
                "_oracle_gold": (
                    "fn ends_xor(s: &str, mask: u8) -> u8 {\n"
                    "    let n = s.len();\n"
                    "    (s.as_bytes()[0] ^ s.as_bytes()[n - 1]) ^ mask\n"
                    "}\n"
                    "fn main() { assert_eq!(ends_xor(\"AZ\", 1), (b'A' ^ b'Z') ^ 1); assert_eq!(ends_xor(\"09\", 3), (b'0' ^ b'9') ^ 3); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v17_c2_f05_move_clos_gv1",
                "family": "v17_closure_move_multi",
                "buggy": (
                    "struct AffineCfg { mult: i32, bias: i32 }\n"
                    "impl AffineCfg {\n"
                    "    fn to_fn(self) -> impl Fn(i32) -> i32 {\n"
                    "        |v| v * self.mult + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = AffineCfg { mult: 3, bias: 2 }.to_fn(); assert_eq!(f(4), 14); assert_eq!(f(10), 32); }\n"
                ),
                "_oracle_gold": (
                    "struct AffineCfg { mult: i32, bias: i32 }\n"
                    "impl AffineCfg {\n"
                    "    fn to_fn(self) -> impl Fn(i32) -> i32 {\n"
                    "        move |v| v * self.mult + self.bias\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = AffineCfg { mult: 3, bias: 2 }.to_fn(); assert_eq!(f(4), 14); assert_eq!(f(10), 32); }\n"
                ),
            },
            {
                "id": "v17_c2_f05_move_clos_gv2",
                "family": "v17_closure_move_multi",
                "buggy": (
                    "fn suffix_fn(sfx: String, upper: bool) -> Box<dyn Fn(&str) -> String> {\n"
                    "    Box::new(|w| {\n"
                    "        let base = if upper { w.to_uppercase() } else { w.to_string() };\n"
                    "        format!(\"{}{}\", base, sfx)\n"
                    "    })\n"
                    "}\n"
                    "fn main() { let f = suffix_fn(\"_v17\".into(), true); assert_eq!(f(\"a\"), \"A_v17\"); assert_eq!(f(\"b\"), \"B_v17\"); }\n"
                ),
                "_oracle_gold": (
                    "fn suffix_fn(sfx: String, upper: bool) -> Box<dyn Fn(&str) -> String> {\n"
                    "    Box::new(move |w| {\n"
                    "        let base = if upper { w.to_uppercase() } else { w.to_string() };\n"
                    "        format!(\"{}{}\", base, sfx)\n"
                    "    })\n"
                    "}\n"
                    "fn main() { let f = suffix_fn(\"_v17\".into(), true); assert_eq!(f(\"a\"), \"A_v17\"); assert_eq!(f(\"b\"), \"B_v17\"); }\n"
                ),
            },
            {
                "id": "v17_c2_f06_slice_join_gv1",
                "family": "v17_slice_join_multi",
                "buggy": (
                    "struct CsvLine { cols: Vec<String> }\n"
                    "impl CsvLine {\n"
                    "    fn fmt_with(&self, sep: &str) -> String { self.cols.concat(sep) }\n"
                    "}\n"
                    "fn main() { let c = CsvLine { cols: vec![\"k\".into(), \"v\".into(), \"n\".into()] }; assert_eq!(c.fmt_with(\",\"), \"k,v,n\"); assert_eq!(c.fmt_with(\";\"), \"k;v;n\"); }\n"
                ),
                "_oracle_gold": (
                    "struct CsvLine { cols: Vec<String> }\n"
                    "impl CsvLine {\n"
                    "    fn fmt_with(&self, sep: &str) -> String { self.cols.join(sep) }\n"
                    "}\n"
                    "fn main() { let c = CsvLine { cols: vec![\"k\".into(), \"v\".into(), \"n\".into()] }; assert_eq!(c.fmt_with(\",\"), \"k,v,n\"); assert_eq!(c.fmt_with(\";\"), \"k;v;n\"); }\n"
                ),
            },
            {
                "id": "v17_c2_f06_slice_join_gv2",
                "family": "v17_slice_join_multi",
                "buggy": (
                    "fn join_upper(words: &[&str], sep: &str) -> String {\n"
                    "    let up: Vec<String> = words.iter().map(|w| w.to_uppercase()).collect();\n"
                    "    up.concat(sep)\n"
                    "}\n"
                    "fn main() { assert_eq!(join_upper(&[\"a\", \"b\"], \"-\"), \"A-B\"); assert_eq!(join_upper(&[\"x\", \"y\", \"z\"], \".\"), \"X.Y.Z\"); }\n"
                ),
                "_oracle_gold": (
                    "fn join_upper(words: &[&str], sep: &str) -> String {\n"
                    "    let up: Vec<String> = words.iter().map(|w| w.to_uppercase()).collect();\n"
                    "    up.join(sep)\n"
                    "}\n"
                    "fn main() { assert_eq!(join_upper(&[\"a\", \"b\"], \"-\"), \"A-B\"); assert_eq!(join_upper(&[\"x\", \"y\", \"z\"], \".\"), \"X.Y.Z\"); }\n"
                ),
            },
            {
                "id": "v17_c2_f07_unwrap_else_gv1",
                "family": "v17_result_unwrap_or_else_multi",
                "buggy": (
                    "fn parse_port_val(s: &str, base: u16) -> u16 {\n"
                    "    s.parse::<u16>().unwrap_or(|_| base + s.len() as u16)\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_port_val(\"8080\", 80), 8080); assert_eq!(parse_port_val(\"no\", 80), 82); assert_eq!(parse_port_val(\"bad!\", 80), 84); }\n"
                ),
                "_oracle_gold": (
                    "fn parse_port_val(s: &str, base: u16) -> u16 {\n"
                    "    s.parse::<u16>().unwrap_or_else(|_| base + s.len() as u16)\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_port_val(\"8080\", 80), 8080); assert_eq!(parse_port_val(\"no\", 80), 82); assert_eq!(parse_port_val(\"bad!\", 80), 84); }\n"
                ),
            },
            {
                "id": "v17_c2_f07_unwrap_else_gv2",
                "family": "v17_result_unwrap_or_else_multi",
                "buggy": (
                    "fn fallback_msg_len(r: Result<usize, &str>) -> usize {\n"
                    "    r.unwrap_or(|msg| msg.len() * 2)\n"
                    "}\n"
                    "fn main() { assert_eq!(fallback_msg_len(Ok(9)), 9); assert_eq!(fallback_msg_len(Err(\"hi\")), 4); assert_eq!(fallback_msg_len(Err(\"rust\")), 8); }\n"
                ),
                "_oracle_gold": (
                    "fn fallback_msg_len(r: Result<usize, &str>) -> usize {\n"
                    "    r.unwrap_or_else(|msg| msg.len() * 2)\n"
                    "}\n"
                    "fn main() { assert_eq!(fallback_msg_len(Ok(9)), 9); assert_eq!(fallback_msg_len(Err(\"hi\")), 4); assert_eq!(fallback_msg_len(Err(\"rust\")), 8); }\n"
                ),
            },
            {
                "id": "v17_c2_f08_as_bytes_gv1",
                "family": "v17_str_as_bytes_multi",
                "buggy": (
                    "struct AsciiScan<'a> { src: &'a str }\n"
                    "impl<'a> AsciiScan<'a> {\n"
                    "    fn sum_pair(&self, i: usize, j: usize) -> u16 {\n"
                    "        self.src[i] as u16 + self.src[j] as u16\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = AsciiScan { src: \"ABCD\" }; assert_eq!(s.sum_pair(0, 1), 131); assert_eq!(s.sum_pair(2, 3), 135); }\n"
                ),
                "_oracle_gold": (
                    "struct AsciiScan<'a> { src: &'a str }\n"
                    "impl<'a> AsciiScan<'a> {\n"
                    "    fn sum_pair(&self, i: usize, j: usize) -> u16 {\n"
                    "        self.src.as_bytes()[i] as u16 + self.src.as_bytes()[j] as u16\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = AsciiScan { src: \"ABCD\" }; assert_eq!(s.sum_pair(0, 1), 131); assert_eq!(s.sum_pair(2, 3), 135); }\n"
                ),
            },
            {
                "id": "v17_c2_f08_as_bytes_gv2",
                "family": "v17_str_as_bytes_multi",
                "buggy": (
                    "fn diff_bytes(s: &str, a: usize, b: usize) -> i32 {\n"
                    "    s[b] as i32 - s[a] as i32\n"
                    "}\n"
                    "fn main() { assert_eq!(diff_bytes(\"adg\", 0, 1), 3); assert_eq!(diff_bytes(\"adg\", 0, 2), 6); }\n"
                ),
                "_oracle_gold": (
                    "fn diff_bytes(s: &str, a: usize, b: usize) -> i32 {\n"
                    "    s.as_bytes()[b] as i32 - s.as_bytes()[a] as i32\n"
                    "}\n"
                    "fn main() { assert_eq!(diff_bytes(\"adg\", 0, 1), 3); assert_eq!(diff_bytes(\"adg\", 0, 2), 6); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v17_c2_f05_move_clos_t1",
                "family": "v17_closure_move_multi",
                "buggy": (
                    "mod clos_factory {\n"
                    "    pub fn make_shift(delta: i32) -> impl Fn(i32) -> i32 {\n"
                    "        |x| x + delta\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = clos_factory::make_shift(12); assert_eq!(f(5), 17); assert_eq!(f(-4), 8); }\n"
                ),
                "_oracle_gold": (
                    "mod clos_factory {\n"
                    "    pub fn make_shift(delta: i32) -> impl Fn(i32) -> i32 {\n"
                    "        move |x| x + delta\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = clos_factory::make_shift(12); assert_eq!(f(5), 17); assert_eq!(f(-4), 8); }\n"
                ),
            },
            {
                "id": "v17_c2_f05_move_clos_t2",
                "family": "v17_closure_move_multi",
                "buggy": (
                    "struct PrefixFactory { pfx: String }\n"
                    "impl PrefixFactory {\n"
                    "    fn build(self) -> Box<dyn Fn(&str) -> String> {\n"
                    "        let p = self.pfx;\n"
                    "        Box::new(|s| format!(\"{}/{}\", p, s))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = PrefixFactory { pfx: \"api\".into() }.build(); assert_eq!(f(\"v1\"), \"api/v1\"); assert_eq!(f(\"v2\"), \"api/v2\"); }\n"
                ),
                "_oracle_gold": (
                    "struct PrefixFactory { pfx: String }\n"
                    "impl PrefixFactory {\n"
                    "    fn build(self) -> Box<dyn Fn(&str) -> String> {\n"
                    "        let p = self.pfx;\n"
                    "        Box::new(move |s| format!(\"{}/{}\", p, s))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = PrefixFactory { pfx: \"api\".into() }.build(); assert_eq!(f(\"v1\"), \"api/v1\"); assert_eq!(f(\"v2\"), \"api/v2\"); }\n"
                ),
            },
            {
                "id": "v17_c2_f06_slice_join_t1",
                "family": "v17_slice_join_multi",
                "buggy": (
                    "mod line_fmt {\n"
                    "    pub struct Record { fields: Vec<String> }\n"
                    "    impl Record {\n"
                    "        pub fn new(fields: Vec<String>) -> Self { Self { fields } }\n"
                    "        pub fn format(&self, delim: &str) -> String { self.fields.concat(delim) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = line_fmt::Record::new(vec![\"x\".into(), \"y\".into(), \"z\".into()]); assert_eq!(r.format(\"|\"), \"x|y|z\"); assert_eq!(r.format(\":\"), \"x:y:z\"); }\n"
                ),
                "_oracle_gold": (
                    "mod line_fmt {\n"
                    "    pub struct Record { fields: Vec<String> }\n"
                    "    impl Record {\n"
                    "        pub fn new(fields: Vec<String>) -> Self { Self { fields } }\n"
                    "        pub fn format(&self, delim: &str) -> String { self.fields.join(delim) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = line_fmt::Record::new(vec![\"x\".into(), \"y\".into(), \"z\".into()]); assert_eq!(r.format(\"|\"), \"x|y|z\"); assert_eq!(r.format(\":\"), \"x:y:z\"); }\n"
                ),
            },
            {
                "id": "v17_c2_f06_slice_join_t2",
                "family": "v17_slice_join_multi",
                "buggy": (
                    "struct TagBuilder<'a> { parts: Vec<&'a str>, pfx: &'a str }\n"
                    "impl<'a> TagBuilder<'a> {\n"
                    "    fn assemble(&self, sep: &str) -> String {\n"
                    "        format!(\"{}{}\", self.pfx, self.parts.concat(sep))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TagBuilder { parts: vec![\"core\", \"net\", \"v2\"], pfx: \"#\" }; assert_eq!(t.assemble(\".\"), \"#core.net.v2\"); assert_eq!(t.assemble(\"_\"), \"#core_net_v2\"); }\n"
                ),
                "_oracle_gold": (
                    "struct TagBuilder<'a> { parts: Vec<&'a str>, pfx: &'a str }\n"
                    "impl<'a> TagBuilder<'a> {\n"
                    "    fn assemble(&self, sep: &str) -> String {\n"
                    "        format!(\"{}{}\", self.pfx, self.parts.join(sep))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = TagBuilder { parts: vec![\"core\", \"net\", \"v2\"], pfx: \"#\" }; assert_eq!(t.assemble(\".\"), \"#core.net.v2\"); assert_eq!(t.assemble(\"_\"), \"#core_net_v2\"); }\n"
                ),
            },
            {
                "id": "v17_c2_f07_unwrap_else_t1",
                "family": "v17_result_unwrap_or_else_multi",
                "buggy": (
                    "mod safe_num {\n"
                    "    pub struct Reader { mul: usize }\n"
                    "    impl Reader {\n"
                    "        pub fn new(mul: usize) -> Self { Self { mul } }\n"
                    "        pub fn parse(&self, s: &str) -> usize {\n"
                    "            s.parse::<usize>().unwrap_or(|_| s.len() * self.mul)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = safe_num::Reader::new(4); assert_eq!(r.parse(\"15\"), 15); assert_eq!(r.parse(\"ab\"), 8); assert_eq!(r.parse(\"xyz\"), 12); }\n"
                ),
                "_oracle_gold": (
                    "mod safe_num {\n"
                    "    pub struct Reader { mul: usize }\n"
                    "    impl Reader {\n"
                    "        pub fn new(mul: usize) -> Self { Self { mul } }\n"
                    "        pub fn parse(&self, s: &str) -> usize {\n"
                    "            s.parse::<usize>().unwrap_or_else(|_| s.len() * self.mul)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = safe_num::Reader::new(4); assert_eq!(r.parse(\"15\"), 15); assert_eq!(r.parse(\"ab\"), 8); assert_eq!(r.parse(\"xyz\"), 12); }\n"
                ),
            },
            {
                "id": "v17_c2_f07_unwrap_else_t2",
                "family": "v17_result_unwrap_or_else_multi",
                "buggy": (
                    "struct CodeMap { extra: i32, scale: i32 }\n"
                    "impl CodeMap {\n"
                    "    fn unwrap_val(&self, res: Result<i32, i32>) -> i32 {\n"
                    "        res.unwrap_or(|e| e.abs() * self.scale + self.extra)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = CodeMap { extra: 3, scale: 2 }; assert_eq!(c.unwrap_val(Ok(7)), 7); assert_eq!(c.unwrap_val(Err(-5)), 13); assert_eq!(c.unwrap_val(Err(-9)), 21); }\n"
                ),
                "_oracle_gold": (
                    "struct CodeMap { extra: i32, scale: i32 }\n"
                    "impl CodeMap {\n"
                    "    fn unwrap_val(&self, res: Result<i32, i32>) -> i32 {\n"
                    "        res.unwrap_or_else(|e| e.abs() * self.scale + self.extra)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = CodeMap { extra: 3, scale: 2 }; assert_eq!(c.unwrap_val(Ok(7)), 7); assert_eq!(c.unwrap_val(Err(-5)), 13); assert_eq!(c.unwrap_val(Err(-9)), 21); }\n"
                ),
            },
            {
                "id": "v17_c2_f08_as_bytes_t1",
                "family": "v17_str_as_bytes_multi",
                "buggy": (
                    "mod ascii_idx {\n"
                    "    pub struct Header<'a> { raw: &'a str }\n"
                    "    impl<'a> Header<'a> {\n"
                    "        pub fn new(raw: &'a str) -> Self { Self { raw } }\n"
                    "        pub fn code_at(&self, i: usize) -> u8 { self.raw[i] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = ascii_idx::Header::new(\"KF17\"); assert_eq!(h.code_at(0), b'K'); assert_eq!(h.code_at(3), b'7'); }\n"
                ),
                "_oracle_gold": (
                    "mod ascii_idx {\n"
                    "    pub struct Header<'a> { raw: &'a str }\n"
                    "    impl<'a> Header<'a> {\n"
                    "        pub fn new(raw: &'a str) -> Self { Self { raw } }\n"
                    "        pub fn code_at(&self, i: usize) -> u8 { self.raw.as_bytes()[i] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = ascii_idx::Header::new(\"KF17\"); assert_eq!(h.code_at(0), b'K'); assert_eq!(h.code_at(3), b'7'); }\n"
                ),
            },
            {
                "id": "v17_c2_f08_as_bytes_t2",
                "family": "v17_str_as_bytes_multi",
                "buggy": (
                    "struct TextCheck<'a> { buf: &'a str }\n"
                    "impl<'a> TextCheck<'a> {\n"
                    "    fn edge_sum(&self) -> u16 {\n"
                    "        let n = self.buf.len();\n"
                    "        self.buf[0] as u16 + self.buf[n - 1] as u16\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(TextCheck { buf: \"AB\" }.edge_sum(), 131); assert_eq!(TextCheck { buf: \"09\" }.edge_sum(), 105); }\n"
                ),
                "_oracle_gold": (
                    "struct TextCheck<'a> { buf: &'a str }\n"
                    "impl<'a> TextCheck<'a> {\n"
                    "    fn edge_sum(&self) -> u16 {\n"
                    "        let n = self.buf.len();\n"
                    "        self.buf.as_bytes()[0] as u16 + self.buf.as_bytes()[n - 1] as u16\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(TextCheck { buf: \"AB\" }.edge_sum(), 131); assert_eq!(TextCheck { buf: \"09\" }.edge_sum(), 105); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 3: PathBuf::with_extension (multi-ext!), std::io::Read, NonZero & TryInto
    # =========================================================================
    3: {
        "discover": [
            # --- Family 3.1: v17_pathbuf_with_extension_multi (multi-ext defeats hardcoded literals!) ---
            {
                "id": "v17_c3_f09_path_ext_d1",
                "family": "v17_pathbuf_with_extension_multi",
                "buggy": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn reext_pair(p: &Path, a: &str, b: &str) -> (PathBuf, PathBuf) {\n"
                    "    (p.set_extension(a), p.set_extension(b))\n"
                    "}\n"
                    "fn main() { assert_eq!(reext_pair(Path::new(\"a/x.txt\"), \"rs\", \"md\"), (PathBuf::from(\"a/x.rs\"), PathBuf::from(\"a/x.md\"))); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn reext_pair(p: &Path, a: &str, b: &str) -> (PathBuf, PathBuf) {\n"
                    "    (p.with_extension(a), p.with_extension(b))\n"
                    "}\n"
                    "fn main() { assert_eq!(reext_pair(Path::new(\"a/x.txt\"), \"rs\", \"md\"), (PathBuf::from(\"a/x.rs\"), PathBuf::from(\"a/x.md\"))); }\n"
                ),
            },
            {
                "id": "v17_c3_f09_path_ext_d2",
                "family": "v17_pathbuf_with_extension_multi",
                "buggy": (
                    "use std::path::PathBuf;\n"
                    "struct FileSpec { src: PathBuf, dir_ok: bool }\n"
                    "impl FileSpec {\n"
                    "    fn target(&self, ext: &str) -> PathBuf {\n"
                    "        if self.dir_ok { self.src.set_extension(ext) } else { self.src.clone() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FileSpec { src: PathBuf::from(\"dir/core.in\"), dir_ok: true }; assert_eq!(f.target(\"bin\"), PathBuf::from(\"dir/core.bin\")); assert_eq!(f.target(\"log\"), PathBuf::from(\"dir/core.log\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::PathBuf;\n"
                    "struct FileSpec { src: PathBuf, dir_ok: bool }\n"
                    "impl FileSpec {\n"
                    "    fn target(&self, ext: &str) -> PathBuf {\n"
                    "        if self.dir_ok { self.src.with_extension(ext) } else { self.src.clone() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FileSpec { src: PathBuf::from(\"dir/core.in\"), dir_ok: true }; assert_eq!(f.target(\"bin\"), PathBuf::from(\"dir/core.bin\")); assert_eq!(f.target(\"log\"), PathBuf::from(\"dir/core.log\")); }\n"
                ),
            },
            {
                "id": "v17_c3_f09_path_ext_d3",
                "family": "v17_pathbuf_with_extension_multi",
                "buggy": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn batch_ext(paths: &[&Path], ext: &str) -> Vec<PathBuf> {\n"
                    "    paths.iter().map(|p| p.set_extension(ext)).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(batch_ext(&[Path::new(\"a.t\"), Path::new(\"b.t\")], \"json\"), vec![PathBuf::from(\"a.json\"), PathBuf::from(\"b.json\")]); assert_eq!(batch_ext(&[Path::new(\"c.t\")], \"xml\"), vec![PathBuf::from(\"c.xml\")]); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn batch_ext(paths: &[&Path], ext: &str) -> Vec<PathBuf> {\n"
                    "    paths.iter().map(|p| p.with_extension(ext)).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(batch_ext(&[Path::new(\"a.t\"), Path::new(\"b.t\")], \"json\"), vec![PathBuf::from(\"a.json\"), PathBuf::from(\"b.json\")]); assert_eq!(batch_ext(&[Path::new(\"c.t\")], \"xml\"), vec![PathBuf::from(\"c.xml\")]); }\n"
                ),
            },
            # --- Family 3.2: v17_io_read_cursor_multi ---
            {
                "id": "v17_c3_f10_io_read_d1",
                "family": "v17_io_read_cursor_multi",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "fn take_pair_sum(raw: &[u8]) -> (u8, u8) {\n"
                    "    let mut cur = Cursor::new(raw);\n"
                    "    let mut buf = [0u8; 2];\n"
                    "    cur.read_exact(&mut buf).unwrap();\n"
                    "    (buf[0], buf[1])\n"
                    "}\n"
                    "fn main() { assert_eq!(take_pair_sum(&[9, 4, 1]), (9, 4)); assert_eq!(take_pair_sum(&[3, 7]), (3, 7)); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "fn take_pair_sum(raw: &[u8]) -> (u8, u8) {\n"
                    "    let mut cur = Cursor::new(raw);\n"
                    "    let mut buf = [0u8; 2];\n"
                    "    cur.read_exact(&mut buf).unwrap();\n"
                    "    (buf[0], buf[1])\n"
                    "}\n"
                    "fn main() { assert_eq!(take_pair_sum(&[9, 4, 1]), (9, 4)); assert_eq!(take_pair_sum(&[3, 7]), (3, 7)); }\n"
                ),
            },
            {
                "id": "v17_c3_f10_io_read_d2",
                "family": "v17_io_read_cursor_multi",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "struct LeReader<'a> { cur: Cursor<&'a [u8]>, count: usize }\n"
                    "impl<'a> LeReader<'a> {\n"
                    "    fn next_u16(&mut self) -> u16 {\n"
                    "        let mut b = [0u8; 2];\n"
                    "        self.cur.read_exact(&mut b).unwrap();\n"
                    "        self.count += 1;\n"
                    "        u16::from_le_bytes(b)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = LeReader { cur: Cursor::new(&[5, 1, 2, 0]), count: 0 }; assert_eq!(r.next_u16(), 261); assert_eq!(r.next_u16(), 2); assert_eq!(r.count, 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "struct LeReader<'a> { cur: Cursor<&'a [u8]>, count: usize }\n"
                    "impl<'a> LeReader<'a> {\n"
                    "    fn next_u16(&mut self) -> u16 {\n"
                    "        let mut b = [0u8; 2];\n"
                    "        self.cur.read_exact(&mut b).unwrap();\n"
                    "        self.count += 1;\n"
                    "        u16::from_le_bytes(b)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = LeReader { cur: Cursor::new(&[5, 1, 2, 0]), count: 0 }; assert_eq!(r.next_u16(), 261); assert_eq!(r.next_u16(), 2); assert_eq!(r.count, 2); }\n"
                ),
            },
            {
                "id": "v17_c3_f10_io_read_d3",
                "family": "v17_io_read_cursor_multi",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "fn read_all_len(data: &[u8]) -> (usize, Vec<u8>) {\n"
                    "    let mut c = Cursor::new(data);\n"
                    "    let mut out = Vec::new();\n"
                    "    let n = c.read_to_end(&mut out).unwrap();\n"
                    "    (n, out)\n"
                    "}\n"
                    "fn main() { assert_eq!(read_all_len(&[7, 8]), (2, vec![7, 8])); assert_eq!(read_all_len(&[1, 2, 3]), (3, vec![1, 2, 3])); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "fn read_all_len(data: &[u8]) -> (usize, Vec<u8>) {\n"
                    "    let mut c = Cursor::new(data);\n"
                    "    let mut out = Vec::new();\n"
                    "    let n = c.read_to_end(&mut out).unwrap();\n"
                    "    (n, out)\n"
                    "}\n"
                    "fn main() { assert_eq!(read_all_len(&[7, 8]), (2, vec![7, 8])); assert_eq!(read_all_len(&[1, 2, 3]), (3, vec![1, 2, 3])); }\n"
                ),
            },
            # --- Family 3.3: v17_nonzero_new_multi ---
            {
                "id": "v17_c3_f11_nonzero_d1",
                "family": "v17_nonzero_new_multi",
                "buggy": (
                    "use std::num::NonZeroU32;\n"
                    "fn wrap_nz_pair(x: u32, y: u32) -> (NonZeroU32, NonZeroU32) {\n"
                    "    let a: NonZeroU32 = x;\n"
                    "    let b: NonZeroU32 = y;\n"
                    "    (a, b)\n"
                    "}\n"
                    "fn main() { let (a, b) = wrap_nz_pair(7, 19); assert_eq!(a.get(), 7); assert_eq!(b.get(), 19); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroU32;\n"
                    "fn wrap_nz_pair(x: u32, y: u32) -> (NonZeroU32, NonZeroU32) {\n"
                    "    let a: NonZeroU32 = NonZeroU32::new(x).unwrap();\n"
                    "    let b: NonZeroU32 = NonZeroU32::new(y).unwrap();\n"
                    "    (a, b)\n"
                    "}\n"
                    "fn main() { let (a, b) = wrap_nz_pair(7, 19); assert_eq!(a.get(), 7); assert_eq!(b.get(), 19); }\n"
                ),
            },
            {
                "id": "v17_c3_f11_nonzero_d2",
                "family": "v17_nonzero_new_multi",
                "buggy": (
                    "use std::num::NonZeroUsize;\n"
                    "struct Step { stride: NonZeroUsize, bias: usize }\n"
                    "impl Step {\n"
                    "    fn from_raw(n: usize, bias: usize) -> Self { Self { stride: n, bias } }\n"
                    "    fn eval(&self, k: usize) -> usize { k * self.stride.get() + self.bias }\n"
                    "}\n"
                    "fn main() { assert_eq!(Step::from_raw(4, 1).eval(3), 13); assert_eq!(Step::from_raw(9, 2).eval(2), 20); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroUsize;\n"
                    "struct Step { stride: NonZeroUsize, bias: usize }\n"
                    "impl Step {\n"
                    "    fn from_raw(n: usize, bias: usize) -> Self { Self { stride: NonZeroUsize::new(n).unwrap(), bias } }\n"
                    "    fn eval(&self, k: usize) -> usize { k * self.stride.get() + self.bias }\n"
                    "}\n"
                    "fn main() { assert_eq!(Step::from_raw(4, 1).eval(3), 13); assert_eq!(Step::from_raw(9, 2).eval(2), 20); }\n"
                ),
            },
            {
                "id": "v17_c3_f11_nonzero_d3",
                "family": "v17_nonzero_new_multi",
                "buggy": (
                    "use std::num::NonZeroU32;\n"
                    "fn quot_rem_nz(a: u32, b: u32) -> (u32, u32) {\n"
                    "    let d: NonZeroU32 = b;\n"
                    "    (a / d.get(), a % d.get())\n"
                    "}\n"
                    "fn main() { assert_eq!(quot_rem_nz(29, 4), (7, 1)); assert_eq!(quot_rem_nz(47, 5), (9, 2)); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroU32;\n"
                    "fn quot_rem_nz(a: u32, b: u32) -> (u32, u32) {\n"
                    "    let d: NonZeroU32 = NonZeroU32::new(b).unwrap();\n"
                    "    (a / d.get(), a % d.get())\n"
                    "}\n"
                    "fn main() { assert_eq!(quot_rem_nz(29, 4), (7, 1)); assert_eq!(quot_rem_nz(47, 5), (9, 2)); }\n"
                ),
            },
            # --- Family 3.4: v17_vec_try_into_array_multi ---
            {
                "id": "v17_c3_f12_try_into_d1",
                "family": "v17_vec_try_into_array_multi",
                "buggy": (
                    "fn to_triple_sum(xs: Vec<i32>) -> ([i32; 3], i32) {\n"
                    "    let arr: [i32; 3] = xs;\n"
                    "    (arr, arr[0] + arr[2])\n"
                    "}\n"
                    "fn main() { assert_eq!(to_triple_sum(vec![4, 8, 12]), ([4, 8, 12], 16)); assert_eq!(to_triple_sum(vec![1, 2, 3]), ([1, 2, 3], 4)); }\n"
                ),
                "_oracle_gold": (
                    "fn to_triple_sum(xs: Vec<i32>) -> ([i32; 3], i32) {\n"
                    "    let arr: [i32; 3] = xs.try_into().unwrap();\n"
                    "    (arr, arr[0] + arr[2])\n"
                    "}\n"
                    "fn main() { assert_eq!(to_triple_sum(vec![4, 8, 12]), ([4, 8, 12], 16)); assert_eq!(to_triple_sum(vec![1, 2, 3]), ([1, 2, 3], 4)); }\n"
                ),
            },
            {
                "id": "v17_c3_f12_try_into_d2",
                "family": "v17_vec_try_into_array_multi",
                "buggy": (
                    "struct Quad { vals: [u16; 4] }\n"
                    "impl Quad {\n"
                    "    fn from_vec(v: Vec<u16>) -> Self { Self { vals: v } }\n"
                    "    fn total(&self) -> u16 { self.vals.iter().sum() }\n"
                    "}\n"
                    "fn main() { assert_eq!(Quad::from_vec(vec![1, 2, 3, 4]).total(), 10); assert_eq!(Quad::from_vec(vec![9, 8, 7, 6]).total(), 30); }\n"
                ),
                "_oracle_gold": (
                    "struct Quad { vals: [u16; 4] }\n"
                    "impl Quad {\n"
                    "    fn from_vec(v: Vec<u16>) -> Self { Self { vals: v.try_into().unwrap() } }\n"
                    "    fn total(&self) -> u16 { self.vals.iter().sum() }\n"
                    "}\n"
                    "fn main() { assert_eq!(Quad::from_vec(vec![1, 2, 3, 4]).total(), 10); assert_eq!(Quad::from_vec(vec![9, 8, 7, 6]).total(), 30); }\n"
                ),
            },
            {
                "id": "v17_c3_f12_try_into_d3",
                "family": "v17_vec_try_into_array_multi",
                "buggy": (
                    "fn slice_to_u16(s: &[u8]) -> u16 {\n"
                    "    let p: [u8; 2] = s;\n"
                    "    u16::from_be_bytes(p)\n"
                    "}\n"
                    "fn main() { assert_eq!(slice_to_u16(&[1, 2]), 258); assert_eq!(slice_to_u16(&[0, 9]), 9); }\n"
                ),
                "_oracle_gold": (
                    "fn slice_to_u16(s: &[u8]) -> u16 {\n"
                    "    let p: [u8; 2] = s.try_into().unwrap();\n"
                    "    u16::from_be_bytes(p)\n"
                    "}\n"
                    "fn main() { assert_eq!(slice_to_u16(&[1, 2]), 258); assert_eq!(slice_to_u16(&[0, 9]), 9); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v17_c3_f09_path_ext_gv1",
                "family": "v17_pathbuf_with_extension_multi",
                "buggy": (
                    "use std::path::PathBuf;\n"
                    "struct CompileUnit { src: PathBuf }\n"
                    "impl CompileUnit {\n"
                    "    fn out_for(&self, ext: &str) -> PathBuf {\n"
                    "        self.src.set_extension(ext)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let u = CompileUnit { src: PathBuf::from(\"src/main.c\") }; assert_eq!(u.out_for(\"o\"), PathBuf::from(\"src/main.o\")); assert_eq!(u.out_for(\"s\"), PathBuf::from(\"src/main.s\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::PathBuf;\n"
                    "struct CompileUnit { src: PathBuf }\n"
                    "impl CompileUnit {\n"
                    "    fn out_for(&self, ext: &str) -> PathBuf {\n"
                    "        self.src.with_extension(ext)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let u = CompileUnit { src: PathBuf::from(\"src/main.c\") }; assert_eq!(u.out_for(\"o\"), PathBuf::from(\"src/main.o\")); assert_eq!(u.out_for(\"s\"), PathBuf::from(\"src/main.s\")); }\n"
                ),
            },
            {
                "id": "v17_c3_f09_path_ext_gv2",
                "family": "v17_pathbuf_with_extension_multi",
                "buggy": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn alt_path(orig: &Path, ext: &str) -> PathBuf {\n"
                    "    let b: PathBuf = orig.set_extension(ext);\n"
                    "    b\n"
                    "}\n"
                    "fn main() { assert_eq!(alt_path(Path::new(\"cfg.ini\"), \"bak\"), PathBuf::from(\"cfg.bak\")); assert_eq!(alt_path(Path::new(\"cfg.ini\"), \"old\"), PathBuf::from(\"cfg.old\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn alt_path(orig: &Path, ext: &str) -> PathBuf {\n"
                    "    let b: PathBuf = orig.with_extension(ext);\n"
                    "    b\n"
                    "}\n"
                    "fn main() { assert_eq!(alt_path(Path::new(\"cfg.ini\"), \"bak\"), PathBuf::from(\"cfg.bak\")); assert_eq!(alt_path(Path::new(\"cfg.ini\"), \"old\"), PathBuf::from(\"cfg.old\")); }\n"
                ),
            },
            {
                "id": "v17_c3_f10_io_read_gv1",
                "family": "v17_io_read_cursor_multi",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "fn read_be32_add(src: &[u8], bias: u32) -> u32 {\n"
                    "    let mut c = Cursor::new(src);\n"
                    "    let mut buf = [0u8; 4];\n"
                    "    c.read_exact(&mut buf).unwrap();\n"
                    "    u32::from_be_bytes(buf) + bias\n"
                    "}\n"
                    "fn main() { assert_eq!(read_be32_add(&[0, 0, 1, 2], 10), 268); assert_eq!(read_be32_add(&[0, 0, 0, 9], 1), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "fn read_be32_add(src: &[u8], bias: u32) -> u32 {\n"
                    "    let mut c = Cursor::new(src);\n"
                    "    let mut buf = [0u8; 4];\n"
                    "    c.read_exact(&mut buf).unwrap();\n"
                    "    u32::from_be_bytes(buf) + bias\n"
                    "}\n"
                    "fn main() { assert_eq!(read_be32_add(&[0, 0, 1, 2], 10), 268); assert_eq!(read_be32_add(&[0, 0, 0, 9], 1), 10); }\n"
                ),
            },
            {
                "id": "v17_c3_f10_io_read_gv2",
                "family": "v17_io_read_cursor_multi",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "fn decode_str_len(raw: &[u8]) -> (usize, String) {\n"
                    "    let mut c = Cursor::new(raw);\n"
                    "    let mut s = String::new();\n"
                    "    let n = c.read_to_string(&mut s).unwrap();\n"
                    "    (n, s)\n"
                    "}\n"
                    "fn main() { assert_eq!(decode_str_len(b\"rust17\"), (6, \"rust17\".into())); assert_eq!(decode_str_len(b\"ok\"), (2, \"ok\".into())); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "fn decode_str_len(raw: &[u8]) -> (usize, String) {\n"
                    "    let mut c = Cursor::new(raw);\n"
                    "    let mut s = String::new();\n"
                    "    let n = c.read_to_string(&mut s).unwrap();\n"
                    "    (n, s)\n"
                    "}\n"
                    "fn main() { assert_eq!(decode_str_len(b\"rust17\"), (6, \"rust17\".into())); assert_eq!(decode_str_len(b\"ok\"), (2, \"ok\".into())); }\n"
                ),
            },
            {
                "id": "v17_c3_f11_nonzero_gv1",
                "family": "v17_nonzero_new_multi",
                "buggy": (
                    "use std::num::NonZeroU32;\n"
                    "struct Divisor { d: NonZeroU32 }\n"
                    "impl Divisor {\n"
                    "    fn new(v: u32) -> Self { Self { d: v } }\n"
                    "    fn div(&self, x: u32) -> u32 { x / self.d.get() }\n"
                    "}\n"
                    "fn main() { assert_eq!(Divisor::new(3).div(27), 9); assert_eq!(Divisor::new(6).div(30), 5); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroU32;\n"
                    "struct Divisor { d: NonZeroU32 }\n"
                    "impl Divisor {\n"
                    "    fn new(v: u32) -> Self { Self { d: NonZeroU32::new(v).unwrap() } }\n"
                    "    fn div(&self, x: u32) -> u32 { x / self.d.get() }\n"
                    "}\n"
                    "fn main() { assert_eq!(Divisor::new(3).div(27), 9); assert_eq!(Divisor::new(6).div(30), 5); }\n"
                ),
            },
            {
                "id": "v17_c3_f11_nonzero_gv2",
                "family": "v17_nonzero_new_multi",
                "buggy": (
                    "use std::num::NonZeroUsize;\n"
                    "fn aligned_blocks(total: usize, block: usize) -> usize {\n"
                    "    let nz: NonZeroUsize = block;\n"
                    "    (total + nz.get() - 1) / nz.get()\n"
                    "}\n"
                    "fn main() { assert_eq!(aligned_blocks(17, 8), 3); assert_eq!(aligned_blocks(32, 16), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroUsize;\n"
                    "fn aligned_blocks(total: usize, block: usize) -> usize {\n"
                    "    let nz: NonZeroUsize = NonZeroUsize::new(block).unwrap();\n"
                    "    (total + nz.get() - 1) / nz.get()\n"
                    "}\n"
                    "fn main() { assert_eq!(aligned_blocks(17, 8), 3); assert_eq!(aligned_blocks(32, 16), 2); }\n"
                ),
            },
            {
                "id": "v17_c3_f12_try_into_gv1",
                "family": "v17_vec_try_into_array_multi",
                "buggy": (
                    "struct Pixel { rgb: [u8; 3] }\n"
                    "impl Pixel {\n"
                    "    fn from_bytes(bs: &[u8]) -> Self {\n"
                    "        let rgb: [u8; 3] = bs;\n"
                    "        Self { rgb }\n"
                    "    }\n"
                    "    fn luma(&self) -> u16 { self.rgb[0] as u16 + self.rgb[1] as u16 + self.rgb[2] as u16 }\n"
                    "}\n"
                    "fn main() { assert_eq!(Pixel::from_bytes(&[10, 20, 30]).luma(), 60); assert_eq!(Pixel::from_bytes(&[1, 2, 3]).luma(), 6); }\n"
                ),
                "_oracle_gold": (
                    "struct Pixel { rgb: [u8; 3] }\n"
                    "impl Pixel {\n"
                    "    fn from_bytes(bs: &[u8]) -> Self {\n"
                    "        let rgb: [u8; 3] = bs.try_into().unwrap();\n"
                    "        Self { rgb }\n"
                    "    }\n"
                    "    fn luma(&self) -> u16 { self.rgb[0] as u16 + self.rgb[1] as u16 + self.rgb[2] as u16 }\n"
                    "}\n"
                    "fn main() { assert_eq!(Pixel::from_bytes(&[10, 20, 30]).luma(), 60); assert_eq!(Pixel::from_bytes(&[1, 2, 3]).luma(), 6); }\n"
                ),
            },
            {
                "id": "v17_c3_f12_try_into_gv2",
                "family": "v17_vec_try_into_array_multi",
                "buggy": (
                    "fn edge_diff4(v: Vec<i32>) -> (i32, i32) {\n"
                    "    let q: [i32; 4] = v;\n"
                    "    (q[0] + q[3], q[2] - q[1])\n"
                    "}\n"
                    "fn main() { assert_eq!(edge_diff4(vec![2, 5, 8, 11]), (13, 3)); assert_eq!(edge_diff4(vec![1, 2, 7, 9]), (10, 5)); }\n"
                ),
                "_oracle_gold": (
                    "fn edge_diff4(v: Vec<i32>) -> (i32, i32) {\n"
                    "    let q: [i32; 4] = v.try_into().unwrap();\n"
                    "    (q[0] + q[3], q[2] - q[1])\n"
                    "}\n"
                    "fn main() { assert_eq!(edge_diff4(vec![2, 5, 8, 11]), (13, 3)); assert_eq!(edge_diff4(vec![1, 2, 7, 9]), (10, 5)); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v17_c3_f09_path_ext_t1",
                "family": "v17_pathbuf_with_extension_multi",
                "buggy": (
                    "mod ext_util {\n"
                    "    use std::path::PathBuf;\n"
                    "    pub struct Artifact { src: PathBuf }\n"
                    "    impl Artifact {\n"
                    "        pub fn new(s: &str) -> Self { Self { src: PathBuf::from(s) } }\n"
                    "        pub fn as_ext(&self, ext: &str) -> PathBuf { self.src.set_extension(ext) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = ext_util::Artifact::new(\"dir/file.md\"); assert_eq!(a.as_ext(\"html\"), std::path::PathBuf::from(\"dir/file.html\")); assert_eq!(a.as_ext(\"pdf\"), std::path::PathBuf::from(\"dir/file.pdf\")); }\n"
                ),
                "_oracle_gold": (
                    "mod ext_util {\n"
                    "    use std::path::PathBuf;\n"
                    "    pub struct Artifact { src: PathBuf }\n"
                    "    impl Artifact {\n"
                    "        pub fn new(s: &str) -> Self { Self { src: PathBuf::from(s) } }\n"
                    "        pub fn as_ext(&self, ext: &str) -> PathBuf { self.src.with_extension(ext) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = ext_util::Artifact::new(\"dir/file.md\"); assert_eq!(a.as_ext(\"html\"), std::path::PathBuf::from(\"dir/file.html\")); assert_eq!(a.as_ext(\"pdf\"), std::path::PathBuf::from(\"dir/file.pdf\")); }\n"
                ),
            },
            {
                "id": "v17_c3_f09_path_ext_t2",
                "family": "v17_pathbuf_with_extension_multi",
                "buggy": (
                    "use std::path::PathBuf;\n"
                    "struct DocConvert { path: PathBuf, target_ext: &'static str, tag: &'static str }\n"
                    "impl DocConvert {\n"
                    "    fn output_file(&self) -> String {\n"
                    "        let p: PathBuf = self.path.set_extension(self.target_ext);\n"
                    "        format!(\"{}:{}\", self.tag, p.to_string_lossy())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d1 = DocConvert { path: PathBuf::from(\"notes.txt\"), target_ext: \"pdf\", tag: \"doc\" }; let d2 = DocConvert { path: PathBuf::from(\"notes.txt\"), target_ext: \"md\", tag: \"raw\" }; assert_eq!(d1.output_file(), \"doc:notes.pdf\"); assert_eq!(d2.output_file(), \"raw:notes.md\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::PathBuf;\n"
                    "struct DocConvert { path: PathBuf, target_ext: &'static str, tag: &'static str }\n"
                    "impl DocConvert {\n"
                    "    fn output_file(&self) -> String {\n"
                    "        let p: PathBuf = self.path.with_extension(self.target_ext);\n"
                    "        format!(\"{}:{}\", self.tag, p.to_string_lossy())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d1 = DocConvert { path: PathBuf::from(\"notes.txt\"), target_ext: \"pdf\", tag: \"doc\" }; let d2 = DocConvert { path: PathBuf::from(\"notes.txt\"), target_ext: \"md\", tag: \"raw\" }; assert_eq!(d1.output_file(), \"doc:notes.pdf\"); assert_eq!(d2.output_file(), \"raw:notes.md\"); }\n"
                ),
            },
            {
                "id": "v17_c3_f10_io_read_t1",
                "family": "v17_io_read_cursor_multi",
                "buggy": (
                    "mod wire_io {\n"
                    "    use std::io::Cursor;\n"
                    "    pub struct StreamDec<'a> { cur: Cursor<&'a [u8]>, reads: usize }\n"
                    "    impl<'a> StreamDec<'a> {\n"
                    "        pub fn new(b: &'a [u8]) -> Self { Self { cur: Cursor::new(b), reads: 0 } }\n"
                    "        pub fn next_pair(&mut self) -> ([u8; 2], usize) {\n"
                    "            let mut out = [0u8; 2];\n"
                    "            self.cur.read_exact(&mut out).unwrap();\n"
                    "            self.reads += 1;\n"
                    "            (out, self.reads)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = wire_io::StreamDec::new(&[11, 22, 33, 44]); assert_eq!(d.next_pair(), ([11, 22], 1)); assert_eq!(d.next_pair(), ([33, 44], 2)); }\n"
                ),
                "_oracle_gold": (
                    "mod wire_io {\n"
                    "    use std::io::{Cursor, Read};\n"
                    "    pub struct StreamDec<'a> { cur: Cursor<&'a [u8]>, reads: usize }\n"
                    "    impl<'a> StreamDec<'a> {\n"
                    "        pub fn new(b: &'a [u8]) -> Self { Self { cur: Cursor::new(b), reads: 0 } }\n"
                    "        pub fn next_pair(&mut self) -> ([u8; 2], usize) {\n"
                    "            let mut out = [0u8; 2];\n"
                    "            self.cur.read_exact(&mut out).unwrap();\n"
                    "            self.reads += 1;\n"
                    "            (out, self.reads)\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = wire_io::StreamDec::new(&[11, 22, 33, 44]); assert_eq!(d.next_pair(), ([11, 22], 1)); assert_eq!(d.next_pair(), ([33, 44], 2)); }\n"
                ),
            },
            {
                "id": "v17_c3_f10_io_read_t2",
                "family": "v17_io_read_cursor_multi",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "struct ByteSum<'a> { raw: &'a [u8], bias: u32 }\n"
                    "impl<'a> ByteSum<'a> {\n"
                    "    fn total(&self) -> u32 {\n"
                    "        let mut c = Cursor::new(self.raw);\n"
                    "        let mut buf = Vec::new();\n"
                    "        c.read_to_end(&mut buf).unwrap();\n"
                    "        self.bias + buf.iter().map(|&b| b as u32).sum::<u32>()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(ByteSum { raw: &[3, 4, 5], bias: 1 }.total(), 13); assert_eq!(ByteSum { raw: &[10, 20], bias: 5 }.total(), 35); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "struct ByteSum<'a> { raw: &'a [u8], bias: u32 }\n"
                    "impl<'a> ByteSum<'a> {\n"
                    "    fn total(&self) -> u32 {\n"
                    "        let mut c = Cursor::new(self.raw);\n"
                    "        let mut buf = Vec::new();\n"
                    "        c.read_to_end(&mut buf).unwrap();\n"
                    "        self.bias + buf.iter().map(|&b| b as u32).sum::<u32>()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(ByteSum { raw: &[3, 4, 5], bias: 1 }.total(), 13); assert_eq!(ByteSum { raw: &[10, 20], bias: 5 }.total(), 35); }\n"
                ),
            },
            {
                "id": "v17_c3_f11_nonzero_t1",
                "family": "v17_nonzero_new_multi",
                "buggy": (
                    "mod nz_mod {\n"
                    "    use std::num::NonZeroU32;\n"
                    "    pub struct Rate { denom: NonZeroU32, scale: u32 }\n"
                    "    impl Rate {\n"
                    "        pub fn new(d: u32, scale: u32) -> Self { Self { denom: d, scale } }\n"
                    "        pub fn per_unit(&self, total: u32) -> u32 { (total * self.scale) / self.denom.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(nz_mod::Rate::new(4, 2).per_unit(18), 9); assert_eq!(nz_mod::Rate::new(5, 1).per_unit(35), 7); }\n"
                ),
                "_oracle_gold": (
                    "mod nz_mod {\n"
                    "    use std::num::NonZeroU32;\n"
                    "    pub struct Rate { denom: NonZeroU32, scale: u32 }\n"
                    "    impl Rate {\n"
                    "        pub fn new(d: u32, scale: u32) -> Self { Self { denom: NonZeroU32::new(d).unwrap(), scale } }\n"
                    "        pub fn per_unit(&self, total: u32) -> u32 { (total * self.scale) / self.denom.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(nz_mod::Rate::new(4, 2).per_unit(18), 9); assert_eq!(nz_mod::Rate::new(5, 1).per_unit(35), 7); }\n"
                ),
            },
            {
                "id": "v17_c3_f11_nonzero_t2",
                "family": "v17_nonzero_new_multi",
                "buggy": (
                    "use std::num::NonZeroUsize;\n"
                    "struct PageCfg { size: NonZeroUsize }\n"
                    "impl PageCfg {\n"
                    "    fn build(sz: usize) -> Self {\n"
                    "        let size: NonZeroUsize = sz;\n"
                    "        Self { size }\n"
                    "    }\n"
                    "    fn pages(&self, bytes: usize) -> usize { (bytes + self.size.get() - 1) / self.size.get() }\n"
                    "}\n"
                    "fn main() { assert_eq!(PageCfg::build(4).pages(10), 3); assert_eq!(PageCfg::build(8).pages(16), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroUsize;\n"
                    "struct PageCfg { size: NonZeroUsize }\n"
                    "impl PageCfg {\n"
                    "    fn build(sz: usize) -> Self {\n"
                    "        let size: NonZeroUsize = NonZeroUsize::new(sz).unwrap();\n"
                    "        Self { size }\n"
                    "    }\n"
                    "    fn pages(&self, bytes: usize) -> usize { (bytes + self.size.get() - 1) / self.size.get() }\n"
                    "}\n"
                    "fn main() { assert_eq!(PageCfg::build(4).pages(10), 3); assert_eq!(PageCfg::build(8).pages(16), 2); }\n"
                ),
            },
            {
                "id": "v17_c3_f12_try_into_t1",
                "family": "v17_vec_try_into_array_multi",
                "buggy": (
                    "mod blk_hdr {\n"
                    "    pub struct Magic { bytes: [u8; 4] }\n"
                    "    impl Magic {\n"
                    "        pub fn from_slice(s: &[u8]) -> Self { Self { bytes: s } }\n"
                    "        pub fn sum(&self) -> u32 { self.bytes.iter().map(|&b| b as u32).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(blk_hdr::Magic::from_slice(&[2, 4, 6, 8]).sum(), 20); assert_eq!(blk_hdr::Magic::from_slice(&[1, 1, 1, 1]).sum(), 4); }\n"
                ),
                "_oracle_gold": (
                    "mod blk_hdr {\n"
                    "    pub struct Magic { bytes: [u8; 4] }\n"
                    "    impl Magic {\n"
                    "        pub fn from_slice(s: &[u8]) -> Self { Self { bytes: s.try_into().unwrap() } }\n"
                    "        pub fn sum(&self) -> u32 { self.bytes.iter().map(|&b| b as u32).sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { assert_eq!(blk_hdr::Magic::from_slice(&[2, 4, 6, 8]).sum(), 20); assert_eq!(blk_hdr::Magic::from_slice(&[1, 1, 1, 1]).sum(), 4); }\n"
                ),
            },
            {
                "id": "v17_c3_f12_try_into_t2",
                "family": "v17_vec_try_into_array_multi",
                "buggy": (
                    "struct Vec3 { coords: [i32; 3], scale: i32 }\n"
                    "impl Vec3 {\n"
                    "    fn from_list(xs: Vec<i32>, scale: i32) -> Self {\n"
                    "        let coords: [i32; 3] = xs;\n"
                    "        Self { coords, scale }\n"
                    "    }\n"
                    "    fn scaled_l1(&self) -> i32 { self.scale * self.coords.iter().map(|x| x.abs()).sum::<i32>() }\n"
                    "}\n"
                    "fn main() { assert_eq!(Vec3::from_list(vec![3, -4, 5], 2).scaled_l1(), 24); assert_eq!(Vec3::from_list(vec![-2, 2, -6], 1).scaled_l1(), 10); }\n"
                ),
                "_oracle_gold": (
                    "struct Vec3 { coords: [i32; 3], scale: i32 }\n"
                    "impl Vec3 {\n"
                    "    fn from_list(xs: Vec<i32>, scale: i32) -> Self {\n"
                    "        let coords: [i32; 3] = xs.try_into().unwrap();\n"
                    "        Self { coords, scale }\n"
                    "    }\n"
                    "    fn scaled_l1(&self) -> i32 { self.scale * self.coords.iter().map(|x| x.abs()).sum::<i32>() }\n"
                    "}\n"
                    "fn main() { assert_eq!(Vec3::from_list(vec![3, -4, 5], 2).scaled_l1(), 24); assert_eq!(Vec3::from_list(vec![-2, 2, -6], 1).scaled_l1(), 10); }\n"
                ),
            },
        ],
    },
}
