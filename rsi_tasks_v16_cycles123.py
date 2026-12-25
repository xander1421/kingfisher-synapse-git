"""Virgin 100%-Brand-New-Family RSI v16 Tasks — Cycles 1, 2, 3 (`12` COMPLETELY NEW Rust Error Families, `84` tasks).

Every single family in V16 has:
  - `0 / 52` family overlap against ALL 26 families in `V8..V14` AND ALL 26 families in `V15`!
  - `0 / 1144` normalized AST skeleton overlap against ALL `1,144` prior tasks in `V8..V15`!
  - `3` DISCOVER + `2` GATE_VAL + `2` HELD_OUT_TEST tasks per family (7 pairwise-unique AST skeletons each).
"""
from __future__ import annotations

from typing import Dict, List

RAW_V16_CYCLES_1_TO_3: Dict[int, Dict[str, List[Dict]]] = {
    # =========================================================================
    # CYCLE 1: Mutable Slice & Vec Structural Operations (4 BRAND-NEW families)
    # =========================================================================
    1: {
        "discover": [
            # --- Family 1.1: v16_slice_swap_noncopy ---
            {
                "id": "v16_c1_f01_swap_d1",
                "family": "v16_slice_swap_noncopy",
                "buggy": (
                    "fn exchange_ends(xs: &mut [String]) {\n"
                    "    let n = xs.len() - 1;\n"
                    "    let tmp = xs[0];\n"
                    "    xs[0] = xs[n];\n"
                    "    xs[n] = tmp;\n"
                    "}\n"
                    "fn main() { let mut v = vec![\"a\".into(), \"b\".into(), \"c\".into()]; exchange_ends(&mut v); assert_eq!(v, vec![\"c\", \"b\", \"a\"]); }\n"
                ),
                "_oracle_gold": (
                    "fn exchange_ends(xs: &mut [String]) {\n"
                    "    let n = xs.len() - 1;\n"
                    "    xs.swap(0, n);\n"
                    "}\n"
                    "fn main() { let mut v = vec![\"a\".into(), \"b\".into(), \"c\".into()]; exchange_ends(&mut v); assert_eq!(v, vec![\"c\", \"b\", \"a\"]); }\n"
                ),
            },
            {
                "id": "v16_c1_f01_swap_d2",
                "family": "v16_slice_swap_noncopy",
                "buggy": (
                    "struct Roster { names: Vec<String> }\n"
                    "impl Roster {\n"
                    "    fn flip_pair(&mut self, i: usize, j: usize) {\n"
                    "        let hold = self.names[i];\n"
                    "        self.names[i] = self.names[j];\n"
                    "        self.names[j] = hold;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Roster { names: vec![\"x\".into(), \"y\".into(), \"z\".into()] }; r.flip_pair(0, 2); assert_eq!(r.names, vec![\"z\", \"y\", \"x\"]); }\n"
                ),
                "_oracle_gold": (
                    "struct Roster { names: Vec<String> }\n"
                    "impl Roster {\n"
                    "    fn flip_pair(&mut self, i: usize, j: usize) {\n"
                    "        self.names.swap(i, j);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = Roster { names: vec![\"x\".into(), \"y\".into(), \"z\".into()] }; r.flip_pair(0, 2); assert_eq!(r.names, vec![\"z\", \"y\", \"x\"]); }\n"
                ),
            },
            {
                "id": "v16_c1_f01_swap_d3",
                "family": "v16_slice_swap_noncopy",
                "buggy": (
                    "fn bubble_first_two(buf: &mut Vec<String>) {\n"
                    "    if buf[0] > buf[1] {\n"
                    "        let t = buf[0];\n"
                    "        buf[0] = buf[1];\n"
                    "        buf[1] = t;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = vec![\"zed\".into(), \"alp\".into()]; bubble_first_two(&mut b); assert_eq!(b, vec![\"alp\", \"zed\"]); }\n"
                ),
                "_oracle_gold": (
                    "fn bubble_first_two(buf: &mut Vec<String>) {\n"
                    "    if buf[0] > buf[1] {\n"
                    "        buf.swap(0, 1);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = vec![\"zed\".into(), \"alp\".into()]; bubble_first_two(&mut b); assert_eq!(b, vec![\"alp\", \"zed\"]); }\n"
                ),
            },
            # --- Family 1.2: v16_slice_chunks_mut_edit ---
            {
                "id": "v16_c1_f02_chunks_mut_d1",
                "family": "v16_slice_chunks_mut_edit",
                "buggy": (
                    "fn bump_chunk_heads(xs: &mut [i32], width: usize, add: i32) {\n"
                    "    for ch in xs.chunks(width) {\n"
                    "        ch[0] += add;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = [1, 2, 3, 4]; bump_chunk_heads(&mut a, 2, 10); assert_eq!(a, [11, 2, 13, 4]); }\n"
                ),
                "_oracle_gold": (
                    "fn bump_chunk_heads(xs: &mut [i32], width: usize, add: i32) {\n"
                    "    for ch in xs.chunks_mut(width) {\n"
                    "        ch[0] += add;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut a = [1, 2, 3, 4]; bump_chunk_heads(&mut a, 2, 10); assert_eq!(a, [11, 2, 13, 4]); }\n"
                ),
            },
            {
                "id": "v16_c1_f02_chunks_mut_d2",
                "family": "v16_slice_chunks_mut_edit",
                "buggy": (
                    "struct FrameBuf { pixels: Vec<u8>, stride: usize }\n"
                    "impl FrameBuf {\n"
                    "    fn zero_row_tails(&mut self) {\n"
                    "        for row in self.pixels.chunks(self.stride) {\n"
                    "            if let Some(last) = row.last_mut() { *last = 0; }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut f = FrameBuf { pixels: vec![5, 9, 7, 8], stride: 2 }; f.zero_row_tails(); assert_eq!(f.pixels, vec![5, 0, 7, 0]); }\n"
                ),
                "_oracle_gold": (
                    "struct FrameBuf { pixels: Vec<u8>, stride: usize }\n"
                    "impl FrameBuf {\n"
                    "    fn zero_row_tails(&mut self) {\n"
                    "        for row in self.pixels.chunks_mut(self.stride) {\n"
                    "            if let Some(last) = row.last_mut() { *last = 0; }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut f = FrameBuf { pixels: vec![5, 9, 7, 8], stride: 2 }; f.zero_row_tails(); assert_eq!(f.pixels, vec![5, 0, 7, 0]); }\n"
                ),
            },
            {
                "id": "v16_c1_f02_chunks_mut_d3",
                "family": "v16_slice_chunks_mut_edit",
                "buggy": (
                    "fn reverse_blocks(data: &mut [i32], sz: usize) {\n"
                    "    for blk in data.chunks(sz) {\n"
                    "        blk.reverse();\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = [1, 2, 3, 4, 5, 6]; reverse_blocks(&mut d, 3); assert_eq!(d, [3, 2, 1, 6, 5, 4]); }\n"
                ),
                "_oracle_gold": (
                    "fn reverse_blocks(data: &mut [i32], sz: usize) {\n"
                    "    for blk in data.chunks_mut(sz) {\n"
                    "        blk.reverse();\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = [1, 2, 3, 4, 5, 6]; reverse_blocks(&mut d, 3); assert_eq!(d, [3, 2, 1, 6, 5, 4]); }\n"
                ),
            },
            # --- Family 1.3: v16_vec_split_off_tail ---
            {
                "id": "v16_c1_f03_split_off_d1",
                "family": "v16_vec_split_off_tail",
                "buggy": (
                    "fn detach_tail(xs: &mut Vec<i32>, at: usize) -> Vec<i32> {\n"
                    "    let tail: Vec<i32> = xs[at..];\n"
                    "    tail\n"
                    "}\n"
                    "fn main() { let mut v = vec![10, 20, 30, 40]; let t = detach_tail(&mut v, 2); assert_eq!(v, vec![10, 20]); assert_eq!(t, vec![30, 40]); }\n"
                ),
                "_oracle_gold": (
                    "fn detach_tail(xs: &mut Vec<i32>, at: usize) -> Vec<i32> {\n"
                    "    let tail: Vec<i32> = xs.split_off(at);\n"
                    "    tail\n"
                    "}\n"
                    "fn main() { let mut v = vec![10, 20, 30, 40]; let t = detach_tail(&mut v, 2); assert_eq!(v, vec![10, 20]); assert_eq!(t, vec![30, 40]); }\n"
                ),
            },
            {
                "id": "v16_c1_f03_split_off_d2",
                "family": "v16_vec_split_off_tail",
                "buggy": (
                    "struct BatchQ { jobs: Vec<String> }\n"
                    "impl BatchQ {\n"
                    "    fn spill_after(&mut self, keep: usize) -> Vec<String> {\n"
                    "        let rest: Vec<String> = self.jobs[keep..];\n"
                    "        rest\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = BatchQ { jobs: vec![\"a\".into(), \"b\".into(), \"c\".into()] }; let s = q.spill_after(1); assert_eq!(q.jobs, vec![\"a\"]); assert_eq!(s, vec![\"b\", \"c\"]); }\n"
                ),
                "_oracle_gold": (
                    "struct BatchQ { jobs: Vec<String> }\n"
                    "impl BatchQ {\n"
                    "    fn spill_after(&mut self, keep: usize) -> Vec<String> {\n"
                    "        let rest: Vec<String> = self.jobs.split_off(keep);\n"
                    "        rest\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = BatchQ { jobs: vec![\"a\".into(), \"b\".into(), \"c\".into()] }; let s = q.spill_after(1); assert_eq!(q.jobs, vec![\"a\"]); assert_eq!(s, vec![\"b\", \"c\"]); }\n"
                ),
            },
            {
                "id": "v16_c1_f03_split_off_d3",
                "family": "v16_vec_split_off_tail",
                "buggy": (
                    "fn bisect_vec(xs: &mut Vec<u32>) -> (usize, Vec<u32>) {\n"
                    "    let mid = xs.len() / 2;\n"
                    "    let hi: Vec<u32> = xs[mid..];\n"
                    "    (xs.len(), hi)\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 3, 4, 5, 6]; let (n, hi) = bisect_vec(&mut v); assert_eq!(n, 3); assert_eq!(hi, vec![4, 5, 6]); }\n"
                ),
                "_oracle_gold": (
                    "fn bisect_vec(xs: &mut Vec<u32>) -> (usize, Vec<u32>) {\n"
                    "    let mid = xs.len() / 2;\n"
                    "    let hi: Vec<u32> = xs.split_off(mid);\n"
                    "    (xs.len(), hi)\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 3, 4, 5, 6]; let (n, hi) = bisect_vec(&mut v); assert_eq!(n, 3); assert_eq!(hi, vec![4, 5, 6]); }\n"
                ),
            },
            # --- Family 1.4: v16_slice_rotate_left_inplace ---
            {
                "id": "v16_c1_f04_rotate_left_d1",
                "family": "v16_slice_rotate_left_inplace",
                "buggy": (
                    "fn shift_ring(xs: &mut [i32], k: usize) {\n"
                    "    xs.rotate(k);\n"
                    "}\n"
                    "fn main() { let mut r = [1, 2, 3, 4, 5]; shift_ring(&mut r, 2); assert_eq!(r, [3, 4, 5, 1, 2]); }\n"
                ),
                "_oracle_gold": (
                    "fn shift_ring(xs: &mut [i32], k: usize) {\n"
                    "    xs.rotate_left(k);\n"
                    "}\n"
                    "fn main() { let mut r = [1, 2, 3, 4, 5]; shift_ring(&mut r, 2); assert_eq!(r, [3, 4, 5, 1, 2]); }\n"
                ),
            },
            {
                "id": "v16_c1_f04_rotate_left_d2",
                "family": "v16_slice_rotate_left_inplace",
                "buggy": (
                    "struct Wheel { slots: Vec<u8> }\n"
                    "impl Wheel {\n"
                    "    fn advance(&mut self, step: usize) {\n"
                    "        let n = self.slots.len();\n"
                    "        self.slots.rotate(step % n);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = Wheel { slots: vec![10, 20, 30, 40] }; w.advance(1); assert_eq!(w.slots, vec![20, 30, 40, 10]); }\n"
                ),
                "_oracle_gold": (
                    "struct Wheel { slots: Vec<u8> }\n"
                    "impl Wheel {\n"
                    "    fn advance(&mut self, step: usize) {\n"
                    "        let n = self.slots.len();\n"
                    "        self.slots.rotate_left(step % n);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = Wheel { slots: vec![10, 20, 30, 40] }; w.advance(1); assert_eq!(w.slots, vec![20, 30, 40, 10]); }\n"
                ),
            },
            {
                "id": "v16_c1_f04_rotate_left_d3",
                "family": "v16_slice_rotate_left_inplace",
                "buggy": (
                    "fn cycle_chars(buf: &mut [char], by: usize) -> char {\n"
                    "    buf.rotate(by);\n"
                    "    buf[0]\n"
                    "}\n"
                    "fn main() { let mut c = ['a', 'b', 'c', 'd']; assert_eq!(cycle_chars(&mut c, 3), 'd'); assert_eq!(c, ['d', 'a', 'b', 'c']); }\n"
                ),
                "_oracle_gold": (
                    "fn cycle_chars(buf: &mut [char], by: usize) -> char {\n"
                    "    buf.rotate_left(by);\n"
                    "    buf[0]\n"
                    "}\n"
                    "fn main() { let mut c = ['a', 'b', 'c', 'd']; assert_eq!(cycle_chars(&mut c, 3), 'd'); assert_eq!(c, ['d', 'a', 'b', 'c']); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v16_c1_f01_swap_gv1",
                "family": "v16_slice_swap_noncopy",
                "buggy": (
                    "struct Deck { cards: Vec<String>, flips: u32 }\n"
                    "impl Deck {\n"
                    "    fn trade(&mut self, a: usize, b: usize) {\n"
                    "        let saved = self.cards[a];\n"
                    "        self.cards[a] = self.cards[b];\n"
                    "        self.cards[b] = saved;\n"
                    "        self.flips += 1;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Deck { cards: vec![\"ace\".into(), \"ten\".into()], flips: 0 }; d.trade(0, 1); assert_eq!(d.cards[0], \"ten\"); assert_eq!(d.flips, 1); }\n"
                ),
                "_oracle_gold": (
                    "struct Deck { cards: Vec<String>, flips: u32 }\n"
                    "impl Deck {\n"
                    "    fn trade(&mut self, a: usize, b: usize) {\n"
                    "        self.cards.swap(a, b);\n"
                    "        self.flips += 1;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = Deck { cards: vec![\"ace\".into(), \"ten\".into()], flips: 0 }; d.trade(0, 1); assert_eq!(d.cards[0], \"ten\"); assert_eq!(d.flips, 1); }\n"
                ),
            },
            {
                "id": "v16_c1_f01_swap_gv2",
                "family": "v16_slice_swap_noncopy",
                "buggy": (
                    "fn mirror_labels(items: &mut [String]) {\n"
                    "    let mut lo = 0;\n"
                    "    let mut hi = items.len() - 1;\n"
                    "    while lo < hi {\n"
                    "        let tmp = items[lo]; items[lo] = items[hi]; items[hi] = tmp;\n"
                    "        lo += 1; hi -= 1;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut xs = vec![\"p\".into(), \"q\".into(), \"r\".into()]; mirror_labels(&mut xs); assert_eq!(xs, vec![\"r\", \"q\", \"p\"]); }\n"
                ),
                "_oracle_gold": (
                    "fn mirror_labels(items: &mut [String]) {\n"
                    "    let mut lo = 0;\n"
                    "    let mut hi = items.len() - 1;\n"
                    "    while lo < hi {\n"
                    "        items.swap(lo, hi);\n"
                    "        lo += 1; hi -= 1;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut xs = vec![\"p\".into(), \"q\".into(), \"r\".into()]; mirror_labels(&mut xs); assert_eq!(xs, vec![\"r\", \"q\", \"p\"]); }\n"
                ),
            },
            {
                "id": "v16_c1_f02_chunks_mut_gv1",
                "family": "v16_slice_chunks_mut_edit",
                "buggy": (
                    "struct AudioTrack { samples: Vec<i32>, ch: usize }\n"
                    "impl AudioTrack {\n"
                    "    fn boost_left(&mut self, gain: i32) {\n"
                    "        for frame in self.samples.chunks(self.ch) { frame[0] *= gain; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = AudioTrack { samples: vec![2, 5, 3, 7], ch: 2 }; t.boost_left(3); assert_eq!(t.samples, vec![6, 5, 9, 7]); }\n"
                ),
                "_oracle_gold": (
                    "struct AudioTrack { samples: Vec<i32>, ch: usize }\n"
                    "impl AudioTrack {\n"
                    "    fn boost_left(&mut self, gain: i32) {\n"
                    "        for frame in self.samples.chunks_mut(self.ch) { frame[0] *= gain; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = AudioTrack { samples: vec![2, 5, 3, 7], ch: 2 }; t.boost_left(3); assert_eq!(t.samples, vec![6, 5, 9, 7]); }\n"
                ),
            },
            {
                "id": "v16_c1_f02_chunks_mut_gv2",
                "family": "v16_slice_chunks_mut_edit",
                "buggy": (
                    "fn sort_tiles(vals: &mut [i32], tile: usize) -> i32 {\n"
                    "    for t in vals.chunks(tile) { t.sort(); }\n"
                    "    vals[0] + vals[tile]\n"
                    "}\n"
                    "fn main() { let mut v = [9, 2, 7, 1]; assert_eq!(sort_tiles(&mut v, 2), 3); assert_eq!(v, [2, 9, 1, 7]); }\n"
                ),
                "_oracle_gold": (
                    "fn sort_tiles(vals: &mut [i32], tile: usize) -> i32 {\n"
                    "    for t in vals.chunks_mut(tile) { t.sort(); }\n"
                    "    vals[0] + vals[tile]\n"
                    "}\n"
                    "fn main() { let mut v = [9, 2, 7, 1]; assert_eq!(sort_tiles(&mut v, 2), 3); assert_eq!(v, [2, 9, 1, 7]); }\n"
                ),
            },
            {
                "id": "v16_c1_f03_split_off_gv1",
                "family": "v16_vec_split_off_tail",
                "buggy": (
                    "struct LogRing { entries: Vec<i32>, cap: usize }\n"
                    "impl LogRing {\n"
                    "    fn trim_overflow(&mut self) -> Vec<i32> {\n"
                    "        if self.entries.len() <= self.cap { return Vec::new(); }\n"
                    "        let over: Vec<i32> = self.entries[self.cap..];\n"
                    "        over\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = LogRing { entries: vec![1, 2, 3, 4], cap: 2 }; let o = l.trim_overflow(); assert_eq!(l.entries, vec![1, 2]); assert_eq!(o, vec![3, 4]); }\n"
                ),
                "_oracle_gold": (
                    "struct LogRing { entries: Vec<i32>, cap: usize }\n"
                    "impl LogRing {\n"
                    "    fn trim_overflow(&mut self) -> Vec<i32> {\n"
                    "        if self.entries.len() <= self.cap { return Vec::new(); }\n"
                    "        let over: Vec<i32> = self.entries.split_off(self.cap);\n"
                    "        over\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut l = LogRing { entries: vec![1, 2, 3, 4], cap: 2 }; let o = l.trim_overflow(); assert_eq!(l.entries, vec![1, 2]); assert_eq!(o, vec![3, 4]); }\n"
                ),
            },
            {
                "id": "v16_c1_f03_split_off_gv2",
                "family": "v16_vec_split_off_tail",
                "buggy": (
                    "fn carve_suffix(buf: &mut Vec<u8>, idx: usize) -> (u8, Vec<u8>) {\n"
                    "    let sfx: Vec<u8> = buf[idx..];\n"
                    "    (buf.iter().sum(), sfx)\n"
                    "}\n"
                    "fn main() { let mut b = vec![2, 3, 9, 1]; let (s, tail) = carve_suffix(&mut b, 2); assert_eq!(s, 5); assert_eq!(tail, vec![9, 1]); }\n"
                ),
                "_oracle_gold": (
                    "fn carve_suffix(buf: &mut Vec<u8>, idx: usize) -> (u8, Vec<u8>) {\n"
                    "    let sfx: Vec<u8> = buf.split_off(idx);\n"
                    "    (buf.iter().sum(), sfx)\n"
                    "}\n"
                    "fn main() { let mut b = vec![2, 3, 9, 1]; let (s, tail) = carve_suffix(&mut b, 2); assert_eq!(s, 5); assert_eq!(tail, vec![9, 1]); }\n"
                ),
            },
            {
                "id": "v16_c1_f04_rotate_left_gv1",
                "family": "v16_slice_rotate_left_inplace",
                "buggy": (
                    "struct Ticker { vals: Vec<i32>, offset: usize }\n"
                    "impl Ticker {\n"
                    "    fn spin(&mut self) -> i32 {\n"
                    "        self.vals.rotate(self.offset);\n"
                    "        self.vals[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = Ticker { vals: vec![4, 8, 12, 16], offset: 2 }; assert_eq!(t.spin(), 12); assert_eq!(t.vals, vec![12, 16, 4, 8]); }\n"
                ),
                "_oracle_gold": (
                    "struct Ticker { vals: Vec<i32>, offset: usize }\n"
                    "impl Ticker {\n"
                    "    fn spin(&mut self) -> i32 {\n"
                    "        self.vals.rotate_left(self.offset);\n"
                    "        self.vals[0]\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = Ticker { vals: vec![4, 8, 12, 16], offset: 2 }; assert_eq!(t.spin(), 12); assert_eq!(t.vals, vec![12, 16, 4, 8]); }\n"
                ),
            },
            {
                "id": "v16_c1_f04_rotate_left_gv2",
                "family": "v16_slice_rotate_left_inplace",
                "buggy": (
                    "fn bring_min_front(xs: &mut [i32]) {\n"
                    "    let pos = xs.iter().enumerate().min_by_key(|&(_, v)| v).unwrap().0;\n"
                    "    xs.rotate(pos);\n"
                    "}\n"
                    "fn main() { let mut v = [7, 9, 2, 5]; bring_min_front(&mut v); assert_eq!(v, [2, 5, 7, 9]); }\n"
                ),
                "_oracle_gold": (
                    "fn bring_min_front(xs: &mut [i32]) {\n"
                    "    let pos = xs.iter().enumerate().min_by_key(|&(_, v)| v).unwrap().0;\n"
                    "    xs.rotate_left(pos);\n"
                    "}\n"
                    "fn main() { let mut v = [7, 9, 2, 5]; bring_min_front(&mut v); assert_eq!(v, [2, 5, 7, 9]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v16_c1_f01_swap_t1",
                "family": "v16_slice_swap_noncopy",
                "buggy": (
                    "mod shelf_ops {\n"
                    "    pub struct BookShelf { titles: Vec<String> }\n"
                    "    impl BookShelf {\n"
                    "        pub fn new(titles: Vec<String>) -> Self { Self { titles } }\n"
                    "        pub fn reorder(&mut self, p: usize, q: usize) {\n"
                    "            let hold = self.titles[p];\n"
                    "            self.titles[p] = self.titles[q];\n"
                    "            self.titles[q] = hold;\n"
                    "        }\n"
                    "        pub fn head(&self) -> &str { &self.titles[0] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = shelf_ops::BookShelf::new(vec![\"k\".into(), \"m\".into()]); s.reorder(0, 1); assert_eq!(s.head(), \"m\"); }\n"
                ),
                "_oracle_gold": (
                    "mod shelf_ops {\n"
                    "    pub struct BookShelf { titles: Vec<String> }\n"
                    "    impl BookShelf {\n"
                    "        pub fn new(titles: Vec<String>) -> Self { Self { titles } }\n"
                    "        pub fn reorder(&mut self, p: usize, q: usize) {\n"
                    "            self.titles.swap(p, q);\n"
                    "        }\n"
                    "        pub fn head(&self) -> &str { &self.titles[0] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = shelf_ops::BookShelf::new(vec![\"k\".into(), \"m\".into()]); s.reorder(0, 1); assert_eq!(s.head(), \"m\"); }\n"
                ),
            },
            {
                "id": "v16_c1_f01_swap_t2",
                "family": "v16_slice_swap_noncopy",
                "buggy": (
                    "struct TagRow { tags: Vec<String>, pivot: usize }\n"
                    "impl TagRow {\n"
                    "    fn promote(&mut self) -> String {\n"
                    "        let p = self.pivot;\n"
                    "        let cur = self.tags[0];\n"
                    "        self.tags[0] = self.tags[p];\n"
                    "        self.tags[p] = cur;\n"
                    "        self.tags[0].clone()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = TagRow { tags: vec![\"lo\".into(), \"mid\".into(), \"hi\".into()], pivot: 2 }; assert_eq!(r.promote(), \"hi\"); assert_eq!(r.tags[2], \"lo\"); }\n"
                ),
                "_oracle_gold": (
                    "struct TagRow { tags: Vec<String>, pivot: usize }\n"
                    "impl TagRow {\n"
                    "    fn promote(&mut self) -> String {\n"
                    "        let p = self.pivot;\n"
                    "        self.tags.swap(0, p);\n"
                    "        self.tags[0].clone()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = TagRow { tags: vec![\"lo\".into(), \"mid\".into(), \"hi\".into()], pivot: 2 }; assert_eq!(r.promote(), \"hi\"); assert_eq!(r.tags[2], \"lo\"); }\n"
                ),
            },
            {
                "id": "v16_c1_f02_chunks_mut_t1",
                "family": "v16_slice_chunks_mut_edit",
                "buggy": (
                    "mod grid_edit {\n"
                    "    pub struct Matrix { cells: Vec<i32>, cols: usize }\n"
                    "    impl Matrix {\n"
                    "        pub fn new(cells: Vec<i32>, cols: usize) -> Self { Self { cells, cols } }\n"
                    "        pub fn inc_first_col(&mut self, d: i32) {\n"
                    "            for row in self.cells.chunks(self.cols) { row[0] += d; }\n"
                    "        }\n"
                    "        pub fn sum(&self) -> i32 { self.cells.iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m = grid_edit::Matrix::new(vec![1, 2, 3, 4], 2); m.inc_first_col(5); assert_eq!(m.sum(), 20); }\n"
                ),
                "_oracle_gold": (
                    "mod grid_edit {\n"
                    "    pub struct Matrix { cells: Vec<i32>, cols: usize }\n"
                    "    impl Matrix {\n"
                    "        pub fn new(cells: Vec<i32>, cols: usize) -> Self { Self { cells, cols } }\n"
                    "        pub fn inc_first_col(&mut self, d: i32) {\n"
                    "            for row in self.cells.chunks_mut(self.cols) { row[0] += d; }\n"
                    "        }\n"
                    "        pub fn sum(&self) -> i32 { self.cells.iter().sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m = grid_edit::Matrix::new(vec![1, 2, 3, 4], 2); m.inc_first_col(5); assert_eq!(m.sum(), 20); }\n"
                ),
            },
            {
                "id": "v16_c1_f02_chunks_mut_t2",
                "family": "v16_slice_chunks_mut_edit",
                "buggy": (
                    "struct PacketBuf { bytes: Vec<u8>, frame: usize }\n"
                    "impl PacketBuf {\n"
                    "    fn flip_headers(&mut self, mask: u8) {\n"
                    "        for pkt in self.bytes.chunks(self.frame) {\n"
                    "            pkt[0] ^= mask;\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PacketBuf { bytes: vec![1, 2, 3, 4], frame: 2 }; p.flip_headers(0xff); assert_eq!(p.bytes, vec![254, 2, 252, 4]); }\n"
                ),
                "_oracle_gold": (
                    "struct PacketBuf { bytes: Vec<u8>, frame: usize }\n"
                    "impl PacketBuf {\n"
                    "    fn flip_headers(&mut self, mask: u8) {\n"
                    "        for pkt in self.bytes.chunks_mut(self.frame) {\n"
                    "            pkt[0] ^= mask;\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PacketBuf { bytes: vec![1, 2, 3, 4], frame: 2 }; p.flip_headers(0xff); assert_eq!(p.bytes, vec![254, 2, 252, 4]); }\n"
                ),
            },
            {
                "id": "v16_c1_f03_split_off_t1",
                "family": "v16_vec_split_off_tail",
                "buggy": (
                    "mod shard_split {\n"
                    "    pub struct Shard { vals: Vec<i32> }\n"
                    "    impl Shard {\n"
                    "        pub fn new(vals: Vec<i32>) -> Self { Self { vals } }\n"
                    "        pub fn cleave(&mut self, cut: usize) -> Vec<i32> {\n"
                    "            let rhs: Vec<i32> = self.vals[cut..];\n"
                    "            rhs\n"
                    "        }\n"
                    "        pub fn left_len(&self) -> usize { self.vals.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = shard_split::Shard::new(vec![5, 6, 7, 8, 9]); let r = s.cleave(2); assert_eq!(s.left_len(), 2); assert_eq!(r, vec![7, 8, 9]); }\n"
                ),
                "_oracle_gold": (
                    "mod shard_split {\n"
                    "    pub struct Shard { vals: Vec<i32> }\n"
                    "    impl Shard {\n"
                    "        pub fn new(vals: Vec<i32>) -> Self { Self { vals } }\n"
                    "        pub fn cleave(&mut self, cut: usize) -> Vec<i32> {\n"
                    "            let rhs: Vec<i32> = self.vals.split_off(cut);\n"
                    "            rhs\n"
                    "        }\n"
                    "        pub fn left_len(&self) -> usize { self.vals.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = shard_split::Shard::new(vec![5, 6, 7, 8, 9]); let r = s.cleave(2); assert_eq!(s.left_len(), 2); assert_eq!(r, vec![7, 8, 9]); }\n"
                ),
            },
            {
                "id": "v16_c1_f03_split_off_t2",
                "family": "v16_vec_split_off_tail",
                "buggy": (
                    "struct WorkList { items: Vec<String>, keep: usize }\n"
                    "impl WorkList {\n"
                    "    fn offload(&mut self) -> Vec<String> {\n"
                    "        let k = self.keep;\n"
                    "        let extra: Vec<String> = self.items[k..];\n"
                    "        extra\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = WorkList { items: vec![\"j1\".into(), \"j2\".into(), \"j3\".into()], keep: 1 }; let e = w.offload(); assert_eq!(w.items, vec![\"j1\"]); assert_eq!(e, vec![\"j2\", \"j3\"]); }\n"
                ),
                "_oracle_gold": (
                    "struct WorkList { items: Vec<String>, keep: usize }\n"
                    "impl WorkList {\n"
                    "    fn offload(&mut self) -> Vec<String> {\n"
                    "        let k = self.keep;\n"
                    "        let extra: Vec<String> = self.items.split_off(k);\n"
                    "        extra\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut w = WorkList { items: vec![\"j1\".into(), \"j2\".into(), \"j3\".into()], keep: 1 }; let e = w.offload(); assert_eq!(w.items, vec![\"j1\"]); assert_eq!(e, vec![\"j2\", \"j3\"]); }\n"
                ),
            },
            {
                "id": "v16_c1_f04_rotate_left_t1",
                "family": "v16_slice_rotate_left_inplace",
                "buggy": (
                    "mod ring_rot {\n"
                    "    pub struct Dial { nums: Vec<u32> }\n"
                    "    impl Dial {\n"
                    "        pub fn new(nums: Vec<u32>) -> Self { Self { nums } }\n"
                    "        pub fn turn(&mut self, k: usize) { self.nums.rotate(k); }\n"
                    "        pub fn front(&self) -> u32 { self.nums[0] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = ring_rot::Dial::new(vec![10, 20, 30]); d.turn(2); assert_eq!(d.front(), 30); }\n"
                ),
                "_oracle_gold": (
                    "mod ring_rot {\n"
                    "    pub struct Dial { nums: Vec<u32> }\n"
                    "    impl Dial {\n"
                    "        pub fn new(nums: Vec<u32>) -> Self { Self { nums } }\n"
                    "        pub fn turn(&mut self, k: usize) { self.nums.rotate_left(k); }\n"
                    "        pub fn front(&self) -> u32 { self.nums[0] }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = ring_rot::Dial::new(vec![10, 20, 30]); d.turn(2); assert_eq!(d.front(), 30); }\n"
                ),
            },
            {
                "id": "v16_c1_f04_rotate_left_t2",
                "family": "v16_slice_rotate_left_inplace",
                "buggy": (
                    "struct ShiftBuf { data: Vec<i32>, stride: usize }\n"
                    "impl ShiftBuf {\n"
                    "    fn step_and_peek(&mut self) -> (i32, i32) {\n"
                    "        self.data.rotate(self.stride);\n"
                    "        (self.data[0], *self.data.last().unwrap())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = ShiftBuf { data: vec![3, 6, 9, 12], stride: 1 }; assert_eq!(s.step_and_peek(), (6, 3)); }\n"
                ),
                "_oracle_gold": (
                    "struct ShiftBuf { data: Vec<i32>, stride: usize }\n"
                    "impl ShiftBuf {\n"
                    "    fn step_and_peek(&mut self) -> (i32, i32) {\n"
                    "        self.data.rotate_left(self.stride);\n"
                    "        (self.data[0], *self.data.last().unwrap())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = ShiftBuf { data: vec![3, 6, 9, 12], stride: 1 }; assert_eq!(s.step_and_peek(), (6, 3)); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 2: Ordered Ranges, Heaps, Drain & Key Dedup (4 BRAND-NEW families)
    # =========================================================================
    2: {
        "discover": [
            # --- Family 2.1: v16_btreemap_range_slice ---
            {
                "id": "v16_c2_f05_btree_range_d1",
                "family": "v16_btreemap_range_slice",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "fn sum_band(m: &BTreeMap<i32, i32>, lo: i32, hi: i32) -> i32 {\n"
                    "    let mut total = 0;\n"
                    "    for (_k, v) in m[lo..=hi] { total += v; }\n"
                    "    total\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(1, 10), (3, 30), (5, 50), (9, 90)]); assert_eq!(sum_band(&m, 2, 6), 80); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "fn sum_band(m: &BTreeMap<i32, i32>, lo: i32, hi: i32) -> i32 {\n"
                    "    let mut total = 0;\n"
                    "    for (_k, v) in m.range(lo..=hi) { total += v; }\n"
                    "    total\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(1, 10), (3, 30), (5, 50), (9, 90)]); assert_eq!(sum_band(&m, 2, 6), 80); }\n"
                ),
            },
            {
                "id": "v16_c2_f05_btree_range_d2",
                "family": "v16_btreemap_range_slice",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct TimeSeries { pts: BTreeMap<u32, i32> }\n"
                    "impl TimeSeries {\n"
                    "    fn count_between(&self, a: u32, b: u32) -> usize {\n"
                    "        self.pts[a..=b].count()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let ts = TimeSeries { pts: BTreeMap::from([(10, 1), (20, 2), (30, 3), (40, 4)]) }; assert_eq!(ts.count_between(15, 35), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct TimeSeries { pts: BTreeMap<u32, i32> }\n"
                    "impl TimeSeries {\n"
                    "    fn count_between(&self, a: u32, b: u32) -> usize {\n"
                    "        self.pts.range(a..=b).count()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let ts = TimeSeries { pts: BTreeMap::from([(10, 1), (20, 2), (30, 3), (40, 4)]) }; assert_eq!(ts.count_between(15, 35), 2); }\n"
                ),
            },
            {
                "id": "v16_c2_f05_btree_range_d3",
                "family": "v16_btreemap_range_slice",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "fn keys_in_span(idx: &BTreeMap<u32, &'static str>, lo: u32, hi: u32) -> Vec<u32> {\n"
                    "    idx[lo..hi].map(|(&k, _)| k).collect()\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(2, \"a\"), (4, \"b\"), (6, \"c\")]); assert_eq!(keys_in_span(&m, 2, 6), vec![2, 4]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "fn keys_in_span(idx: &BTreeMap<u32, &'static str>, lo: u32, hi: u32) -> Vec<u32> {\n"
                    "    idx.range(lo..hi).map(|(&k, _)| k).collect()\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(2, \"a\"), (4, \"b\"), (6, \"c\")]); assert_eq!(keys_in_span(&m, 2, 6), vec![2, 4]); }\n"
                ),
            },
            # --- Family 2.2: v16_binaryheap_peek_mut ---
            {
                "id": "v16_c2_f06_peek_mut_d1",
                "family": "v16_binaryheap_peek_mut",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "fn halve_max(h: &mut BinaryHeap<i32>) {\n"
                    "    if let Some(top) = h.peek() {\n"
                    "        *top /= 2;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([4, 20, 7]); halve_max(&mut h); assert_eq!(h.pop(), Some(10)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "fn halve_max(h: &mut BinaryHeap<i32>) {\n"
                    "    if let Some(mut top) = h.peek_mut() {\n"
                    "        *top /= 2;\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([4, 20, 7]); halve_max(&mut h); assert_eq!(h.pop(), Some(10)); }\n"
                ),
            },
            {
                "id": "v16_c2_f06_peek_mut_d2",
                "family": "v16_binaryheap_peek_mut",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "struct PrioPool { q: BinaryHeap<u32>, decay: u32 }\n"
                    "impl PrioPool {\n"
                    "    fn cool_top(&mut self) {\n"
                    "        if let Some(top) = self.q.peek() {\n"
                    "            *top = top.saturating_sub(self.decay);\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PrioPool { q: BinaryHeap::from([3, 15, 9]), decay: 8 }; p.cool_top(); assert_eq!(p.q.pop(), Some(9)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "struct PrioPool { q: BinaryHeap<u32>, decay: u32 }\n"
                    "impl PrioPool {\n"
                    "    fn cool_top(&mut self) {\n"
                    "        if let Some(mut top) = self.q.peek_mut() {\n"
                    "            *top = top.saturating_sub(self.decay);\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut p = PrioPool { q: BinaryHeap::from([3, 15, 9]), decay: 8 }; p.cool_top(); assert_eq!(p.q.pop(), Some(9)); }\n"
                ),
            },
            {
                "id": "v16_c2_f06_peek_mut_d3",
                "family": "v16_binaryheap_peek_mut",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "fn boost_peak(heap: &mut BinaryHeap<i32>, add: i32) -> i32 {\n"
                    "    if let Some(mx) = heap.peek() { *mx += add; }\n"
                    "    *heap.peek().unwrap()\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([2, 8, 5]); assert_eq!(boost_peak(&mut h, 4), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "fn boost_peak(heap: &mut BinaryHeap<i32>, add: i32) -> i32 {\n"
                    "    if let Some(mut mx) = heap.peek_mut() { *mx += add; }\n"
                    "    *heap.peek().unwrap()\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([2, 8, 5]); assert_eq!(boost_peak(&mut h, 4), 12); }\n"
                ),
            },
            # --- Family 2.3: v16_vec_drain_subrange ---
            {
                "id": "v16_c2_f07_vec_drain_d1",
                "family": "v16_vec_drain_subrange",
                "buggy": (
                    "fn pluck_window(xs: &mut Vec<String>, lo: usize, hi: usize) -> Vec<String> {\n"
                    "    let cut: Vec<String> = xs[lo..hi];\n"
                    "    cut\n"
                    "}\n"
                    "fn main() { let mut v = vec![\"a\".into(), \"b\".into(), \"c\".into(), \"d\".into()]; let c = pluck_window(&mut v, 1, 3); assert_eq!(c, vec![\"b\", \"c\"]); assert_eq!(v, vec![\"a\", \"d\"]); }\n"
                ),
                "_oracle_gold": (
                    "fn pluck_window(xs: &mut Vec<String>, lo: usize, hi: usize) -> Vec<String> {\n"
                    "    let cut: Vec<String> = xs.drain(lo..hi).collect();\n"
                    "    cut\n"
                    "}\n"
                    "fn main() { let mut v = vec![\"a\".into(), \"b\".into(), \"c\".into(), \"d\".into()]; let c = pluck_window(&mut v, 1, 3); assert_eq!(c, vec![\"b\", \"c\"]); assert_eq!(v, vec![\"a\", \"d\"]); }\n"
                ),
            },
            {
                "id": "v16_c2_f07_vec_drain_d2",
                "family": "v16_vec_drain_subrange",
                "buggy": (
                    "struct Inbox { msgs: Vec<i32> }\n"
                    "impl Inbox {\n"
                    "    fn take_front(&mut self, k: usize) -> Vec<i32> {\n"
                    "        let batch: Vec<i32> = self.msgs[..k];\n"
                    "        batch\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut box1 = Inbox { msgs: vec![10, 20, 30, 40] }; let b = box1.take_front(2); assert_eq!(b, vec![10, 20]); assert_eq!(box1.msgs, vec![30, 40]); }\n"
                ),
                "_oracle_gold": (
                    "struct Inbox { msgs: Vec<i32> }\n"
                    "impl Inbox {\n"
                    "    fn take_front(&mut self, k: usize) -> Vec<i32> {\n"
                    "        let batch: Vec<i32> = self.msgs.drain(..k).collect();\n"
                    "        batch\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut box1 = Inbox { msgs: vec![10, 20, 30, 40] }; let b = box1.take_front(2); assert_eq!(b, vec![10, 20]); assert_eq!(box1.msgs, vec![30, 40]); }\n"
                ),
            },
            {
                "id": "v16_c2_f07_vec_drain_d3",
                "family": "v16_vec_drain_subrange",
                "buggy": (
                    "fn excise_middle(buf: &mut Vec<u32>, a: usize, b: usize) -> (Vec<u32>, usize) {\n"
                    "    let out: Vec<u32> = buf[a..b];\n"
                    "    (out, buf.len())\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 3, 4, 5]; let (m, rem) = excise_middle(&mut v, 1, 4); assert_eq!(m, vec![2, 3, 4]); assert_eq!(rem, 2); }\n"
                ),
                "_oracle_gold": (
                    "fn excise_middle(buf: &mut Vec<u32>, a: usize, b: usize) -> (Vec<u32>, usize) {\n"
                    "    let out: Vec<u32> = buf.drain(a..b).collect();\n"
                    "    (out, buf.len())\n"
                    "}\n"
                    "fn main() { let mut v = vec![1, 2, 3, 4, 5]; let (m, rem) = excise_middle(&mut v, 1, 4); assert_eq!(m, vec![2, 3, 4]); assert_eq!(rem, 2); }\n"
                ),
            },
            # --- Family 2.4: v16_vec_dedup_by_key ---
            {
                "id": "v16_c2_f08_dedup_key_d1",
                "family": "v16_vec_dedup_by_key",
                "buggy": (
                    "struct Event { id: u32, payload: i32 }\n"
                    "fn collapse_dups(evts: &mut Vec<Event>) -> usize {\n"
                    "    evts.dedup(|e| e.id);\n"
                    "    evts.len()\n"
                    "}\n"
                    "fn main() { let mut v = vec![Event { id: 1, payload: 5 }, Event { id: 1, payload: 9 }, Event { id: 2, payload: 3 }]; assert_eq!(collapse_dups(&mut v), 2); }\n"
                ),
                "_oracle_gold": (
                    "struct Event { id: u32, payload: i32 }\n"
                    "fn collapse_dups(evts: &mut Vec<Event>) -> usize {\n"
                    "    evts.dedup_by_key(|e| e.id);\n"
                    "    evts.len()\n"
                    "}\n"
                    "fn main() { let mut v = vec![Event { id: 1, payload: 5 }, Event { id: 1, payload: 9 }, Event { id: 2, payload: 3 }]; assert_eq!(collapse_dups(&mut v), 2); }\n"
                ),
            },
            {
                "id": "v16_c2_f08_dedup_key_d2",
                "family": "v16_vec_dedup_by_key",
                "buggy": (
                    "fn unique_tens(nums: &mut Vec<i32>) {\n"
                    "    nums.dedup(|x| *x / 10);\n"
                    "}\n"
                    "fn main() { let mut n = vec![11, 14, 22, 29, 31]; unique_tens(&mut n); assert_eq!(n, vec![11, 22, 31]); }\n"
                ),
                "_oracle_gold": (
                    "fn unique_tens(nums: &mut Vec<i32>) {\n"
                    "    nums.dedup_by_key(|x| *x / 10);\n"
                    "}\n"
                    "fn main() { let mut n = vec![11, 14, 22, 29, 31]; unique_tens(&mut n); assert_eq!(n, vec![11, 22, 31]); }\n"
                ),
            },
            {
                "id": "v16_c2_f08_dedup_key_d3",
                "family": "v16_vec_dedup_by_key",
                "buggy": (
                    "struct MetricLog { rows: Vec<(u8, &'static str)> }\n"
                    "impl MetricLog {\n"
                    "    fn compact(&mut self) -> usize {\n"
                    "        self.rows.dedup(|r| r.0);\n"
                    "        self.rows.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m = MetricLog { rows: vec![(1, \"a\"), (1, \"b\"), (2, \"c\")] }; assert_eq!(m.compact(), 2); }\n"
                ),
                "_oracle_gold": (
                    "struct MetricLog { rows: Vec<(u8, &'static str)> }\n"
                    "impl MetricLog {\n"
                    "    fn compact(&mut self) -> usize {\n"
                    "        self.rows.dedup_by_key(|r| r.0);\n"
                    "        self.rows.len()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut m = MetricLog { rows: vec![(1, \"a\"), (1, \"b\"), (2, \"c\")] }; assert_eq!(m.compact(), 2); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v16_c2_f05_btree_range_gv1",
                "family": "v16_btreemap_range_slice",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct Ledger { rows: BTreeMap<i32, i32>, bonus: i32 }\n"
                    "impl Ledger {\n"
                    "    fn window_sum(&self, a: i32, b: i32) -> i32 {\n"
                    "        self.rows[a..=b].map(|(_, &v)| v + self.bonus).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = Ledger { rows: BTreeMap::from([(1, 2), (4, 5), (8, 9)]), bonus: 1 }; assert_eq!(l.window_sum(1, 5), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct Ledger { rows: BTreeMap<i32, i32>, bonus: i32 }\n"
                    "impl Ledger {\n"
                    "    fn window_sum(&self, a: i32, b: i32) -> i32 {\n"
                    "        self.rows.range(a..=b).map(|(_, &v)| v + self.bonus).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = Ledger { rows: BTreeMap::from([(1, 2), (4, 5), (8, 9)]), bonus: 1 }; assert_eq!(l.window_sum(1, 5), 9); }\n"
                ),
            },
            {
                "id": "v16_c2_f05_btree_range_gv2",
                "family": "v16_btreemap_range_slice",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "fn max_in_range(m: &BTreeMap<u32, i32>, lo: u32, hi: u32) -> i32 {\n"
                    "    m[lo..=hi].map(|(_, &v)| v).max().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(1, 99), (3, 12), (5, 25), (9, 88)]); assert_eq!(max_in_range(&m, 2, 6), 25); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "fn max_in_range(m: &BTreeMap<u32, i32>, lo: u32, hi: u32) -> i32 {\n"
                    "    m.range(lo..=hi).map(|(_, &v)| v).max().unwrap_or(0)\n"
                    "}\n"
                    "fn main() { let m = BTreeMap::from([(1, 99), (3, 12), (5, 25), (9, 88)]); assert_eq!(max_in_range(&m, 2, 6), 25); }\n"
                ),
            },
            {
                "id": "v16_c2_f06_peek_mut_gv1",
                "family": "v16_binaryheap_peek_mut",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "struct Scheduler { ranks: BinaryHeap<i32> }\n"
                    "impl Scheduler {\n"
                    "    fn penalize(&mut self, drop: i32) -> i32 {\n"
                    "        if let Some(hi) = self.ranks.peek() { *hi -= drop; }\n"
                    "        *self.ranks.peek().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Scheduler { ranks: BinaryHeap::from([5, 18, 12]) }; assert_eq!(s.penalize(10), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "struct Scheduler { ranks: BinaryHeap<i32> }\n"
                    "impl Scheduler {\n"
                    "    fn penalize(&mut self, drop: i32) -> i32 {\n"
                    "        if let Some(mut hi) = self.ranks.peek_mut() { *hi -= drop; }\n"
                    "        *self.ranks.peek().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = Scheduler { ranks: BinaryHeap::from([5, 18, 12]) }; assert_eq!(s.penalize(10), 12); }\n"
                ),
            },
            {
                "id": "v16_c2_f06_peek_mut_gv2",
                "family": "v16_binaryheap_peek_mut",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "fn cap_highest(h: &mut BinaryHeap<u32>, limit: u32) {\n"
                    "    if let Some(v) = h.peek() {\n"
                    "        if *v > limit { *v = limit; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([4, 30, 11]); cap_highest(&mut h, 10); assert_eq!(h.pop(), Some(11)); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "fn cap_highest(h: &mut BinaryHeap<u32>, limit: u32) {\n"
                    "    if let Some(mut v) = h.peek_mut() {\n"
                    "        if *v > limit { *v = limit; }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut h = BinaryHeap::from([4, 30, 11]); cap_highest(&mut h, 10); assert_eq!(h.pop(), Some(11)); }\n"
                ),
            },
            {
                "id": "v16_c2_f07_vec_drain_gv1",
                "family": "v16_vec_drain_subrange",
                "buggy": (
                    "struct StreamQ { items: Vec<String>, batch: usize }\n"
                    "impl StreamQ {\n"
                    "    fn pop_chunk(&mut self) -> Vec<String> {\n"
                    "        let n = self.batch.min(self.items.len());\n"
                    "        let out: Vec<String> = self.items[..n];\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = StreamQ { items: vec![\"a\".into(), \"b\".into(), \"c\".into()], batch: 2 }; assert_eq!(s.pop_chunk(), vec![\"a\", \"b\"]); assert_eq!(s.items, vec![\"c\"]); }\n"
                ),
                "_oracle_gold": (
                    "struct StreamQ { items: Vec<String>, batch: usize }\n"
                    "impl StreamQ {\n"
                    "    fn pop_chunk(&mut self) -> Vec<String> {\n"
                    "        let n = self.batch.min(self.items.len());\n"
                    "        let out: Vec<String> = self.items.drain(..n).collect();\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = StreamQ { items: vec![\"a\".into(), \"b\".into(), \"c\".into()], batch: 2 }; assert_eq!(s.pop_chunk(), vec![\"a\", \"b\"]); assert_eq!(s.items, vec![\"c\"]); }\n"
                ),
            },
            {
                "id": "v16_c2_f07_vec_drain_gv2",
                "family": "v16_vec_drain_subrange",
                "buggy": (
                    "fn snip_span(vals: &mut Vec<i32>, start: usize, end: usize) -> i32 {\n"
                    "    let cut: Vec<i32> = vals[start..end];\n"
                    "    cut.iter().sum()\n"
                    "}\n"
                    "fn main() { let mut v = vec![2, 4, 6, 8]; assert_eq!(snip_span(&mut v, 1, 3), 10); assert_eq!(v, vec![2, 8]); }\n"
                ),
                "_oracle_gold": (
                    "fn snip_span(vals: &mut Vec<i32>, start: usize, end: usize) -> i32 {\n"
                    "    let cut: Vec<i32> = vals.drain(start..end).collect();\n"
                    "    cut.iter().sum()\n"
                    "}\n"
                    "fn main() { let mut v = vec![2, 4, 6, 8]; assert_eq!(snip_span(&mut v, 1, 3), 10); assert_eq!(v, vec![2, 8]); }\n"
                ),
            },
            {
                "id": "v16_c2_f08_dedup_key_gv1",
                "family": "v16_vec_dedup_by_key",
                "buggy": (
                    "struct Rec { grp: u16, score: i32 }\n"
                    "struct Table { rows: Vec<Rec> }\n"
                    "impl Table {\n"
                    "    fn dedup_groups(&mut self) -> i32 {\n"
                    "        self.rows.dedup(|r| r.grp);\n"
                    "        self.rows.iter().map(|r| r.score).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = Table { rows: vec![Rec { grp: 2, score: 10 }, Rec { grp: 2, score: 99 }, Rec { grp: 5, score: 4 }] }; assert_eq!(t.dedup_groups(), 14); }\n"
                ),
                "_oracle_gold": (
                    "struct Rec { grp: u16, score: i32 }\n"
                    "struct Table { rows: Vec<Rec> }\n"
                    "impl Table {\n"
                    "    fn dedup_groups(&mut self) -> i32 {\n"
                    "        self.rows.dedup_by_key(|r| r.grp);\n"
                    "        self.rows.iter().map(|r| r.score).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut t = Table { rows: vec![Rec { grp: 2, score: 10 }, Rec { grp: 2, score: 99 }, Rec { grp: 5, score: 4 }] }; assert_eq!(t.dedup_groups(), 14); }\n"
                ),
            },
            {
                "id": "v16_c2_f08_dedup_key_gv2",
                "family": "v16_vec_dedup_by_key",
                "buggy": (
                    "fn merge_same_len(words: &mut Vec<&'static str>) -> usize {\n"
                    "    words.dedup(|w| w.len());\n"
                    "    words.len()\n"
                    "}\n"
                    "fn main() { let mut w = vec![\"aa\", \"bb\", \"ccc\", \"dd\"]; assert_eq!(merge_same_len(&mut w), 3); }\n"
                ),
                "_oracle_gold": (
                    "fn merge_same_len(words: &mut Vec<&'static str>) -> usize {\n"
                    "    words.dedup_by_key(|w| w.len());\n"
                    "    words.len()\n"
                    "}\n"
                    "fn main() { let mut w = vec![\"aa\", \"bb\", \"ccc\", \"dd\"]; assert_eq!(merge_same_len(&mut w), 3); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v16_c2_f05_btree_range_t1",
                "family": "v16_btreemap_range_slice",
                "buggy": (
                    "mod idx_band {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    pub struct PriceBook { map: BTreeMap<u32, i32> }\n"
                    "    impl PriceBook {\n"
                    "        pub fn new(map: BTreeMap<u32, i32>) -> Self { Self { map } }\n"
                    "        pub fn band_total(&self, lo: u32, hi: u32) -> i32 {\n"
                    "            self.map[lo..=hi].map(|(_, &v)| v).sum()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = idx_band::PriceBook::new(std::collections::BTreeMap::from([(10, 3), (20, 7), (30, 11), (40, 2)])); assert_eq!(p.band_total(15, 35), 18); }\n"
                ),
                "_oracle_gold": (
                    "mod idx_band {\n"
                    "    use std::collections::BTreeMap;\n"
                    "    pub struct PriceBook { map: BTreeMap<u32, i32> }\n"
                    "    impl PriceBook {\n"
                    "        pub fn new(map: BTreeMap<u32, i32>) -> Self { Self { map } }\n"
                    "        pub fn band_total(&self, lo: u32, hi: u32) -> i32 {\n"
                    "            self.map.range(lo..=hi).map(|(_, &v)| v).sum()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let p = idx_band::PriceBook::new(std::collections::BTreeMap::from([(10, 3), (20, 7), (30, 11), (40, 2)])); assert_eq!(p.band_total(15, 35), 18); }\n"
                ),
            },
            {
                "id": "v16_c2_f05_btree_range_t2",
                "family": "v16_btreemap_range_slice",
                "buggy": (
                    "use std::collections::BTreeMap;\n"
                    "struct SensorArchive { readings: BTreeMap<i32, i32>, scale: i32 }\n"
                    "impl SensorArchive {\n"
                    "    fn scaled_slice(&self, lo: i32, hi: i32) -> Vec<i32> {\n"
                    "        let mut out = Vec::new();\n"
                    "        for (_, &v) in self.readings[lo..hi] { out.push(v * self.scale); }\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SensorArchive { readings: BTreeMap::from([(1, 2), (2, 4), (3, 6)]), scale: 3 }; assert_eq!(s.scaled_slice(1, 3), vec![6, 12]); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BTreeMap;\n"
                    "struct SensorArchive { readings: BTreeMap<i32, i32>, scale: i32 }\n"
                    "impl SensorArchive {\n"
                    "    fn scaled_slice(&self, lo: i32, hi: i32) -> Vec<i32> {\n"
                    "        let mut out = Vec::new();\n"
                    "        for (_, &v) in self.readings.range(lo..hi) { out.push(v * self.scale); }\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SensorArchive { readings: BTreeMap::from([(1, 2), (2, 4), (3, 6)]), scale: 3 }; assert_eq!(s.scaled_slice(1, 3), vec![6, 12]); }\n"
                ),
            },
            {
                "id": "v16_c2_f06_peek_mut_t1",
                "family": "v16_binaryheap_peek_mut",
                "buggy": (
                    "mod prio_box {\n"
                    "    use std::collections::BinaryHeap;\n"
                    "    pub struct JobHeap { h: BinaryHeap<i32> }\n"
                    "    impl JobHeap {\n"
                    "        pub fn new(xs: Vec<i32>) -> Self { Self { h: BinaryHeap::from(xs) } }\n"
                    "        pub fn shave_top(&mut self, amt: i32) {\n"
                    "            if let Some(t) = self.h.peek() { *t -= amt; }\n"
                    "        }\n"
                    "        pub fn max(&self) -> Option<i32> { self.h.peek().copied() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut j = prio_box::JobHeap::new(vec![3, 14, 9]); j.shave_top(7); assert_eq!(j.max(), Some(9)); }\n"
                ),
                "_oracle_gold": (
                    "mod prio_box {\n"
                    "    use std::collections::BinaryHeap;\n"
                    "    pub struct JobHeap { h: BinaryHeap<i32> }\n"
                    "    impl JobHeap {\n"
                    "        pub fn new(xs: Vec<i32>) -> Self { Self { h: BinaryHeap::from(xs) } }\n"
                    "        pub fn shave_top(&mut self, amt: i32) {\n"
                    "            if let Some(mut t) = self.h.peek_mut() { *t -= amt; }\n"
                    "        }\n"
                    "        pub fn max(&self) -> Option<i32> { self.h.peek().copied() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut j = prio_box::JobHeap::new(vec![3, 14, 9]); j.shave_top(7); assert_eq!(j.max(), Some(9)); }\n"
                ),
            },
            {
                "id": "v16_c2_f06_peek_mut_t2",
                "family": "v16_binaryheap_peek_mut",
                "buggy": (
                    "use std::collections::BinaryHeap;\n"
                    "struct LoadBal { loads: BinaryHeap<u32>, cap: u32 }\n"
                    "impl LoadBal {\n"
                    "    fn trim_peak(&mut self) -> u32 {\n"
                    "        if let Some(top) = self.loads.peek() {\n"
                    "            if *top > self.cap { *top = self.cap; }\n"
                    "        }\n"
                    "        *self.loads.peek().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = LoadBal { loads: BinaryHeap::from([6, 25, 14]), cap: 10 }; assert_eq!(b.trim_peak(), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::collections::BinaryHeap;\n"
                    "struct LoadBal { loads: BinaryHeap<u32>, cap: u32 }\n"
                    "impl LoadBal {\n"
                    "    fn trim_peak(&mut self) -> u32 {\n"
                    "        if let Some(mut top) = self.loads.peek_mut() {\n"
                    "            if *top > self.cap { *top = self.cap; }\n"
                    "        }\n"
                    "        *self.loads.peek().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = LoadBal { loads: BinaryHeap::from([6, 25, 14]), cap: 10 }; assert_eq!(b.trim_peak(), 14); }\n"
                ),
            },
            {
                "id": "v16_c2_f07_vec_drain_t1",
                "family": "v16_vec_drain_subrange",
                "buggy": (
                    "mod pipe_drain {\n"
                    "    pub struct Queue { buf: Vec<String> }\n"
                    "    impl Queue {\n"
                    "        pub fn new(buf: Vec<String>) -> Self { Self { buf } }\n"
                    "        pub fn take_range(&mut self, lo: usize, hi: usize) -> Vec<String> {\n"
                    "            let seg: Vec<String> = self.buf[lo..hi];\n"
                    "            seg\n"
                    "        }\n"
                    "        pub fn rem(&self) -> usize { self.buf.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = pipe_drain::Queue::new(vec![\"w\".into(), \"x\".into(), \"y\".into(), \"z\".into()]); assert_eq!(q.take_range(1, 3), vec![\"x\", \"y\"]); assert_eq!(q.rem(), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod pipe_drain {\n"
                    "    pub struct Queue { buf: Vec<String> }\n"
                    "    impl Queue {\n"
                    "        pub fn new(buf: Vec<String>) -> Self { Self { buf } }\n"
                    "        pub fn take_range(&mut self, lo: usize, hi: usize) -> Vec<String> {\n"
                    "            let seg: Vec<String> = self.buf.drain(lo..hi).collect();\n"
                    "            seg\n"
                    "        }\n"
                    "        pub fn rem(&self) -> usize { self.buf.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut q = pipe_drain::Queue::new(vec![\"w\".into(), \"x\".into(), \"y\".into(), \"z\".into()]); assert_eq!(q.take_range(1, 3), vec![\"x\", \"y\"]); assert_eq!(q.rem(), 2); }\n"
                ),
            },
            {
                "id": "v16_c2_f07_vec_drain_t2",
                "family": "v16_vec_drain_subrange",
                "buggy": (
                    "struct BatchBuf { nums: Vec<i32>, take: usize }\n"
                    "impl BatchBuf {\n"
                    "    fn consume_prefix(&mut self) -> (i32, usize) {\n"
                    "        let k = self.take;\n"
                    "        let head: Vec<i32> = self.nums[..k];\n"
                    "        (head.iter().sum(), self.nums.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = BatchBuf { nums: vec![5, 7, 11, 13], take: 2 }; assert_eq!(b.consume_prefix(), (12, 2)); }\n"
                ),
                "_oracle_gold": (
                    "struct BatchBuf { nums: Vec<i32>, take: usize }\n"
                    "impl BatchBuf {\n"
                    "    fn consume_prefix(&mut self) -> (i32, usize) {\n"
                    "        let k = self.take;\n"
                    "        let head: Vec<i32> = self.nums.drain(..k).collect();\n"
                    "        (head.iter().sum(), self.nums.len())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = BatchBuf { nums: vec![5, 7, 11, 13], take: 2 }; assert_eq!(b.consume_prefix(), (12, 2)); }\n"
                ),
            },
            {
                "id": "v16_c2_f08_dedup_key_t1",
                "family": "v16_vec_dedup_by_key",
                "buggy": (
                    "mod log_merge {\n"
                    "    pub struct Entry { pub tag: u8, pub val: i32 }\n"
                    "    pub struct Stream { xs: Vec<Entry> }\n"
                    "    impl Stream {\n"
                    "        pub fn new(xs: Vec<Entry>) -> Self { Self { xs } }\n"
                    "        pub fn squash(&mut self) -> usize { self.xs.dedup(|e| e.tag); self.xs.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = log_merge::Stream::new(vec![log_merge::Entry { tag: 3, val: 1 }, log_merge::Entry { tag: 3, val: 2 }, log_merge::Entry { tag: 4, val: 9 }]); assert_eq!(s.squash(), 2); }\n"
                ),
                "_oracle_gold": (
                    "mod log_merge {\n"
                    "    pub struct Entry { pub tag: u8, pub val: i32 }\n"
                    "    pub struct Stream { xs: Vec<Entry> }\n"
                    "    impl Stream {\n"
                    "        pub fn new(xs: Vec<Entry>) -> Self { Self { xs } }\n"
                    "        pub fn squash(&mut self) -> usize { self.xs.dedup_by_key(|e| e.tag); self.xs.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = log_merge::Stream::new(vec![log_merge::Entry { tag: 3, val: 1 }, log_merge::Entry { tag: 3, val: 2 }, log_merge::Entry { tag: 4, val: 9 }]); assert_eq!(s.squash(), 2); }\n"
                ),
            },
            {
                "id": "v16_c2_f08_dedup_key_t2",
                "family": "v16_vec_dedup_by_key",
                "buggy": (
                    "struct Bucketed { vals: Vec<i32>, div: i32 }\n"
                    "impl Bucketed {\n"
                    "    fn reduce(&mut self) -> Vec<i32> {\n"
                    "        let d = self.div;\n"
                    "        self.vals.dedup(|v| *v / d);\n"
                    "        self.vals.clone()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Bucketed { vals: vec![10, 12, 21, 24, 30], div: 10 }; assert_eq!(b.reduce(), vec![10, 21, 30]); }\n"
                ),
                "_oracle_gold": (
                    "struct Bucketed { vals: Vec<i32>, div: i32 }\n"
                    "impl Bucketed {\n"
                    "    fn reduce(&mut self) -> Vec<i32> {\n"
                    "        let d = self.div;\n"
                    "        self.vals.dedup_by_key(|v| *v / d);\n"
                    "        self.vals.clone()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut b = Bucketed { vals: vec![10, 12, 21, 24, 30], div: 10 }; assert_eq!(b.reduce(), vec![10, 21, 30]); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 3: Rc COW/Unwrap, PathBuf & std::io::Read (4 BRAND-NEW families)
    # =========================================================================
    3: {
        "discover": [
            # --- Family 3.1: v16_rc_make_mut_cow ---
            {
                "id": "v16_c3_f09_rc_makemut_d1",
                "family": "v16_rc_make_mut_cow",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "fn append_cow(rc: &mut Rc<Vec<i32>>, x: i32) {\n"
                    "    rc.push(x);\n"
                    "}\n"
                    "fn main() { let a = Rc::new(vec![1, 2]); let mut b = Rc::clone(&a); append_cow(&mut b, 3); assert_eq!(*a, vec![1, 2]); assert_eq!(*b, vec![1, 2, 3]); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "fn append_cow(rc: &mut Rc<Vec<i32>>, x: i32) {\n"
                    "    Rc::make_mut(rc).push(x);\n"
                    "}\n"
                    "fn main() { let a = Rc::new(vec![1, 2]); let mut b = Rc::clone(&a); append_cow(&mut b, 3); assert_eq!(*a, vec![1, 2]); assert_eq!(*b, vec![1, 2, 3]); }\n"
                ),
            },
            {
                "id": "v16_c3_f09_rc_makemut_d2",
                "family": "v16_rc_make_mut_cow",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct SharedText { s: Rc<String> }\n"
                    "impl SharedText {\n"
                    "    fn extend_tag(&mut self, tag: &str) {\n"
                    "        self.s.push_str(tag);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let base = Rc::new(String::from(\"hi\")); let mut t = SharedText { s: Rc::clone(&base) }; t.extend_tag(\"!\"); assert_eq!(*base, \"hi\"); assert_eq!(*t.s, \"hi!\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct SharedText { s: Rc<String> }\n"
                    "impl SharedText {\n"
                    "    fn extend_tag(&mut self, tag: &str) {\n"
                    "        Rc::make_mut(&mut self.s).push_str(tag);\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let base = Rc::new(String::from(\"hi\")); let mut t = SharedText { s: Rc::clone(&base) }; t.extend_tag(\"!\"); assert_eq!(*base, \"hi\"); assert_eq!(*t.s, \"hi!\"); }\n"
                ),
            },
            {
                "id": "v16_c3_f09_rc_makemut_d3",
                "family": "v16_rc_make_mut_cow",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "fn bump_shared(r: &mut Rc<i32>, delta: i32) {\n"
                    "    *r += delta;\n"
                    "}\n"
                    "fn main() { let orig = Rc::new(10); let mut dup = Rc::clone(&orig); bump_shared(&mut dup, 5); assert_eq!(*orig, 10); assert_eq!(*dup, 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "fn bump_shared(r: &mut Rc<i32>, delta: i32) {\n"
                    "    *Rc::make_mut(r) += delta;\n"
                    "}\n"
                    "fn main() { let orig = Rc::new(10); let mut dup = Rc::clone(&orig); bump_shared(&mut dup, 5); assert_eq!(*orig, 10); assert_eq!(*dup, 15); }\n"
                ),
            },
            # --- Family 3.2: v16_rc_try_unwrap_nonclone ---
            {
                "id": "v16_c3_f10_rc_unwrap_d1",
                "family": "v16_rc_try_unwrap_nonclone",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct Token(u32);\n"
                    "fn reclaim(rc: Rc<Token>) -> Token {\n"
                    "    let t: Token = rc;\n"
                    "    t\n"
                    "}\n"
                    "fn main() { let t = reclaim(Rc::new(Token(42))); assert_eq!(t.0, 42); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct Token(u32);\n"
                    "fn reclaim(rc: Rc<Token>) -> Token {\n"
                    "    let t: Token = Rc::try_unwrap(rc).ok().unwrap();\n"
                    "    t\n"
                    "}\n"
                    "fn main() { let t = reclaim(Rc::new(Token(42))); assert_eq!(t.0, 42); }\n"
                ),
            },
            {
                "id": "v16_c3_f10_rc_unwrap_d2",
                "family": "v16_rc_try_unwrap_nonclone",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct Secret { val: i32 }\n"
                    "struct Vault { inner: Rc<Secret> }\n"
                    "impl Vault {\n"
                    "    fn unpack(self) -> Secret { self.inner }\n"
                    "}\n"
                    "fn main() { let v = Vault { inner: Rc::new(Secret { val: 77 }) }; assert_eq!(v.unpack().val, 77); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct Secret { val: i32 }\n"
                    "struct Vault { inner: Rc<Secret> }\n"
                    "impl Vault {\n"
                    "    fn unpack(self) -> Secret { Rc::try_unwrap(self.inner).ok().unwrap() }\n"
                    "}\n"
                    "fn main() { let v = Vault { inner: Rc::new(Secret { val: 77 }) }; assert_eq!(v.unpack().val, 77); }\n"
                ),
            },
            {
                "id": "v16_c3_f10_rc_unwrap_d3",
                "family": "v16_rc_try_unwrap_nonclone",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct NonCopyBox { id: u16 }\n"
                    "fn take_owned(p: Rc<NonCopyBox>) -> u16 {\n"
                    "    let owned: NonCopyBox = p;\n"
                    "    owned.id + 1\n"
                    "}\n"
                    "fn main() { assert_eq!(take_owned(Rc::new(NonCopyBox { id: 9 })), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct NonCopyBox { id: u16 }\n"
                    "fn take_owned(p: Rc<NonCopyBox>) -> u16 {\n"
                    "    let owned: NonCopyBox = Rc::try_unwrap(p).ok().unwrap();\n"
                    "    owned.id + 1\n"
                    "}\n"
                    "fn main() { assert_eq!(take_owned(Rc::new(NonCopyBox { id: 9 })), 10); }\n"
                ),
            },
            # --- Family 3.3: v16_pathbuf_with_extension ---
            {
                "id": "v16_c3_f11_path_ext_d1",
                "family": "v16_pathbuf_with_extension",
                "buggy": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn swap_ext(p: &Path, ext: &str) -> PathBuf {\n"
                    "    p.set_extension(ext)\n"
                    "}\n"
                    "fn main() { assert_eq!(swap_ext(Path::new(\"a/foo.txt\"), \"rs\"), PathBuf::from(\"a/foo.rs\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn swap_ext(p: &Path, ext: &str) -> PathBuf {\n"
                    "    p.with_extension(ext)\n"
                    "}\n"
                    "fn main() { assert_eq!(swap_ext(Path::new(\"a/foo.txt\"), \"rs\"), PathBuf::from(\"a/foo.rs\")); }\n"
                ),
            },
            {
                "id": "v16_c3_f11_path_ext_d2",
                "family": "v16_pathbuf_with_extension",
                "buggy": (
                    "use std::path::PathBuf;\n"
                    "struct AssetSpec { src: PathBuf }\n"
                    "impl AssetSpec {\n"
                    "    fn compiled_path(&self) -> PathBuf {\n"
                    "        self.src.set_extension(\"bin\")\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = AssetSpec { src: PathBuf::from(\"mod/core.src\") }; assert_eq!(a.compiled_path(), PathBuf::from(\"mod/core.bin\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::PathBuf;\n"
                    "struct AssetSpec { src: PathBuf }\n"
                    "impl AssetSpec {\n"
                    "    fn compiled_path(&self) -> PathBuf {\n"
                    "        self.src.with_extension(\"bin\")\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let a = AssetSpec { src: PathBuf::from(\"mod/core.src\") }; assert_eq!(a.compiled_path(), PathBuf::from(\"mod/core.bin\")); }\n"
                ),
            },
            {
                "id": "v16_c3_f11_path_ext_d3",
                "family": "v16_pathbuf_with_extension",
                "buggy": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn to_json_paths(paths: &[&Path]) -> Vec<PathBuf> {\n"
                    "    paths.iter().map(|p| p.set_extension(\"json\")).collect()\n"
                    "}\n"
                    "fn main() { let out = to_json_paths(&[Path::new(\"a.toml\"), Path::new(\"b.yaml\")]); assert_eq!(out, vec![PathBuf::from(\"a.json\"), PathBuf::from(\"b.json\")]); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn to_json_paths(paths: &[&Path]) -> Vec<PathBuf> {\n"
                    "    paths.iter().map(|p| p.with_extension(\"json\")).collect()\n"
                    "}\n"
                    "fn main() { let out = to_json_paths(&[Path::new(\"a.toml\"), Path::new(\"b.yaml\")]); assert_eq!(out, vec![PathBuf::from(\"a.json\"), PathBuf::from(\"b.json\")]); }\n"
                ),
            },
            # --- Family 3.4: v16_io_read_cursor_import ---
            {
                "id": "v16_c3_f12_io_read_d1",
                "family": "v16_io_read_cursor_import",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "fn read_two(raw: &[u8]) -> [u8; 2] {\n"
                    "    let mut cur = Cursor::new(raw);\n"
                    "    let mut buf = [0u8; 2];\n"
                    "    cur.read_exact(&mut buf).unwrap();\n"
                    "    buf\n"
                    "}\n"
                    "fn main() { assert_eq!(read_two(&[9, 4, 1]), [9, 4]); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "fn read_two(raw: &[u8]) -> [u8; 2] {\n"
                    "    let mut cur = Cursor::new(raw);\n"
                    "    let mut buf = [0u8; 2];\n"
                    "    cur.read_exact(&mut buf).unwrap();\n"
                    "    buf\n"
                    "}\n"
                    "fn main() { assert_eq!(read_two(&[9, 4, 1]), [9, 4]); }\n"
                ),
            },
            {
                "id": "v16_c3_f12_io_read_d2",
                "family": "v16_io_read_cursor_import",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "struct ByteReader<'a> { cur: Cursor<&'a [u8]> }\n"
                    "impl<'a> ByteReader<'a> {\n"
                    "    fn read_u16_le(&mut self) -> u16 {\n"
                    "        let mut b = [0u8; 2];\n"
                    "        self.cur.read_exact(&mut b).unwrap();\n"
                    "        u16::from_le_bytes(b)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = ByteReader { cur: Cursor::new(&[0x05, 0x01]) }; assert_eq!(r.read_u16_le(), 261); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "struct ByteReader<'a> { cur: Cursor<&'a [u8]> }\n"
                    "impl<'a> ByteReader<'a> {\n"
                    "    fn read_u16_le(&mut self) -> u16 {\n"
                    "        let mut b = [0u8; 2];\n"
                    "        self.cur.read_exact(&mut b).unwrap();\n"
                    "        u16::from_le_bytes(b)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut r = ByteReader { cur: Cursor::new(&[0x05, 0x01]) }; assert_eq!(r.read_u16_le(), 261); }\n"
                ),
            },
            {
                "id": "v16_c3_f12_io_read_d3",
                "family": "v16_io_read_cursor_import",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "fn slurp_all(data: &[u8]) -> Vec<u8> {\n"
                    "    let mut cur = Cursor::new(data);\n"
                    "    let mut out = Vec::new();\n"
                    "    cur.read_to_end(&mut out).unwrap();\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(slurp_all(&[7, 8, 9]), vec![7, 8, 9]); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "fn slurp_all(data: &[u8]) -> Vec<u8> {\n"
                    "    let mut cur = Cursor::new(data);\n"
                    "    let mut out = Vec::new();\n"
                    "    cur.read_to_end(&mut out).unwrap();\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(slurp_all(&[7, 8, 9]), vec![7, 8, 9]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v16_c3_f09_rc_makemut_gv1",
                "family": "v16_rc_make_mut_cow",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct DocState { lines: Rc<Vec<String>> }\n"
                    "impl DocState {\n"
                    "    fn add_line(&mut self, ln: &str) {\n"
                    "        self.lines.push(ln.to_string());\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let snap = Rc::new(vec![\"a\".into()]); let mut d = DocState { lines: Rc::clone(&snap) }; d.add_line(\"b\"); assert_eq!(snap.len(), 1); assert_eq!(d.lines.len(), 2); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct DocState { lines: Rc<Vec<String>> }\n"
                    "impl DocState {\n"
                    "    fn add_line(&mut self, ln: &str) {\n"
                    "        Rc::make_mut(&mut self.lines).push(ln.to_string());\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let snap = Rc::new(vec![\"a\".into()]); let mut d = DocState { lines: Rc::clone(&snap) }; d.add_line(\"b\"); assert_eq!(snap.len(), 1); assert_eq!(d.lines.len(), 2); }\n"
                ),
            },
            {
                "id": "v16_c3_f09_rc_makemut_gv2",
                "family": "v16_rc_make_mut_cow",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "fn double_first(v: &mut Rc<Vec<i32>>) -> i32 {\n"
                    "    v[0] *= 2;\n"
                    "    v[0]\n"
                    "}\n"
                    "fn main() { let a = Rc::new(vec![6, 3]); let mut b = Rc::clone(&a); assert_eq!(double_first(&mut b), 12); assert_eq!(a[0], 6); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "fn double_first(v: &mut Rc<Vec<i32>>) -> i32 {\n"
                    "    let m = Rc::make_mut(v);\n"
                    "    m[0] *= 2;\n"
                    "    m[0]\n"
                    "}\n"
                    "fn main() { let a = Rc::new(vec![6, 3]); let mut b = Rc::clone(&a); assert_eq!(double_first(&mut b), 12); assert_eq!(a[0], 6); }\n"
                ),
            },
            {
                "id": "v16_c3_f10_rc_unwrap_gv1",
                "family": "v16_rc_try_unwrap_nonclone",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct Handle { fd: i32 }\n"
                    "struct Owner { h: Rc<Handle> }\n"
                    "impl Owner {\n"
                    "    fn release(self) -> Handle {\n"
                    "        let out: Handle = self.h;\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let o = Owner { h: Rc::new(Handle { fd: 11 }) }; assert_eq!(o.release().fd, 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct Handle { fd: i32 }\n"
                    "struct Owner { h: Rc<Handle> }\n"
                    "impl Owner {\n"
                    "    fn release(self) -> Handle {\n"
                    "        let out: Handle = Rc::try_unwrap(self.h).ok().unwrap();\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let o = Owner { h: Rc::new(Handle { fd: 11 }) }; assert_eq!(o.release().fd, 11); }\n"
                ),
            },
            {
                "id": "v16_c3_f10_rc_unwrap_gv2",
                "family": "v16_rc_try_unwrap_nonclone",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct Permit(usize);\n"
                    "fn consume_permit(p: Rc<Permit>, mult: usize) -> usize {\n"
                    "    let raw: Permit = p;\n"
                    "    raw.0 * mult\n"
                    "}\n"
                    "fn main() { assert_eq!(consume_permit(Rc::new(Permit(6)), 4), 24); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct Permit(usize);\n"
                    "fn consume_permit(p: Rc<Permit>, mult: usize) -> usize {\n"
                    "    let raw: Permit = Rc::try_unwrap(p).ok().unwrap();\n"
                    "    raw.0 * mult\n"
                    "}\n"
                    "fn main() { assert_eq!(consume_permit(Rc::new(Permit(6)), 4), 24); }\n"
                ),
            },
            {
                "id": "v16_c3_f11_path_ext_gv1",
                "family": "v16_pathbuf_with_extension",
                "buggy": (
                    "use std::path::PathBuf;\n"
                    "struct BuildUnit { file: PathBuf, ext: &'static str }\n"
                    "impl BuildUnit {\n"
                    "    fn artifact(&self) -> PathBuf {\n"
                    "        self.file.set_extension(self.ext)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let u = BuildUnit { file: PathBuf::from(\"src/app.c\"), ext: \"o\" }; assert_eq!(u.artifact(), PathBuf::from(\"src/app.o\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::PathBuf;\n"
                    "struct BuildUnit { file: PathBuf, ext: &'static str }\n"
                    "impl BuildUnit {\n"
                    "    fn artifact(&self) -> PathBuf {\n"
                    "        self.file.with_extension(self.ext)\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let u = BuildUnit { file: PathBuf::from(\"src/app.c\"), ext: \"o\" }; assert_eq!(u.artifact(), PathBuf::from(\"src/app.o\")); }\n"
                ),
            },
            {
                "id": "v16_c3_f11_path_ext_gv2",
                "family": "v16_pathbuf_with_extension",
                "buggy": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn backup_name(orig: &Path) -> PathBuf {\n"
                    "    let b: PathBuf = orig.set_extension(\"bak\");\n"
                    "    b\n"
                    "}\n"
                    "fn main() { assert_eq!(backup_name(Path::new(\"cfg.ini\")), PathBuf::from(\"cfg.bak\")); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::{Path, PathBuf};\n"
                    "fn backup_name(orig: &Path) -> PathBuf {\n"
                    "    let b: PathBuf = orig.with_extension(\"bak\");\n"
                    "    b\n"
                    "}\n"
                    "fn main() { assert_eq!(backup_name(Path::new(\"cfg.ini\")), PathBuf::from(\"cfg.bak\")); }\n"
                ),
            },
            {
                "id": "v16_c3_f12_io_read_gv1",
                "family": "v16_io_read_cursor_import",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "fn read_u32_be(src: &[u8]) -> u32 {\n"
                    "    let mut c = Cursor::new(src);\n"
                    "    let mut buf = [0u8; 4];\n"
                    "    c.read_exact(&mut buf).unwrap();\n"
                    "    u32::from_be_bytes(buf)\n"
                    "}\n"
                    "fn main() { assert_eq!(read_u32_be(&[0, 0, 1, 2]), 258); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "fn read_u32_be(src: &[u8]) -> u32 {\n"
                    "    let mut c = Cursor::new(src);\n"
                    "    let mut buf = [0u8; 4];\n"
                    "    c.read_exact(&mut buf).unwrap();\n"
                    "    u32::from_be_bytes(buf)\n"
                    "}\n"
                    "fn main() { assert_eq!(read_u32_be(&[0, 0, 1, 2]), 258); }\n"
                ),
            },
            {
                "id": "v16_c3_f12_io_read_gv2",
                "family": "v16_io_read_cursor_import",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "fn read_text(raw: &[u8]) -> String {\n"
                    "    let mut c = Cursor::new(raw);\n"
                    "    let mut s = String::new();\n"
                    "    c.read_to_string(&mut s).unwrap();\n"
                    "    s\n"
                    "}\n"
                    "fn main() { assert_eq!(read_text(b\"rust16\"), \"rust16\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "fn read_text(raw: &[u8]) -> String {\n"
                    "    let mut c = Cursor::new(raw);\n"
                    "    let mut s = String::new();\n"
                    "    c.read_to_string(&mut s).unwrap();\n"
                    "    s\n"
                    "}\n"
                    "fn main() { assert_eq!(read_text(b\"rust16\"), \"rust16\"); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v16_c3_f09_rc_makemut_t1",
                "family": "v16_rc_make_mut_cow",
                "buggy": (
                    "mod cow_vec {\n"
                    "    use std::rc::Rc;\n"
                    "    pub struct ListSnap { items: Rc<Vec<i32>> }\n"
                    "    impl ListSnap {\n"
                    "        pub fn from_rc(items: Rc<Vec<i32>>) -> Self { Self { items } }\n"
                    "        pub fn push_val(&mut self, v: i32) { self.items.push(v); }\n"
                    "        pub fn len(&self) -> usize { self.items.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = std::rc::Rc::new(vec![1, 2]); let mut s = cow_vec::ListSnap::from_rc(std::rc::Rc::clone(&r)); s.push_val(9); assert_eq!(r.len(), 2); assert_eq!(s.len(), 3); }\n"
                ),
                "_oracle_gold": (
                    "mod cow_vec {\n"
                    "    use std::rc::Rc;\n"
                    "    pub struct ListSnap { items: Rc<Vec<i32>> }\n"
                    "    impl ListSnap {\n"
                    "        pub fn from_rc(items: Rc<Vec<i32>>) -> Self { Self { items } }\n"
                    "        pub fn push_val(&mut self, v: i32) { Rc::make_mut(&mut self.items).push(v); }\n"
                    "        pub fn len(&self) -> usize { self.items.len() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = std::rc::Rc::new(vec![1, 2]); let mut s = cow_vec::ListSnap::from_rc(std::rc::Rc::clone(&r)); s.push_val(9); assert_eq!(r.len(), 2); assert_eq!(s.len(), 3); }\n"
                ),
            },
            {
                "id": "v16_c3_f09_rc_makemut_t2",
                "family": "v16_rc_make_mut_cow",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct NoteCopy { body: Rc<String>, sfx: &'static str }\n"
                    "impl NoteCopy {\n"
                    "    fn stamp(&mut self) -> String {\n"
                    "        self.body.push_str(self.sfx);\n"
                    "        self.body.to_string()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"doc\")); let mut n = NoteCopy { body: Rc::clone(&r), sfx: \"_v2\" }; assert_eq!(n.stamp(), \"doc_v2\"); assert_eq!(*r, \"doc\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct NoteCopy { body: Rc<String>, sfx: &'static str }\n"
                    "impl NoteCopy {\n"
                    "    fn stamp(&mut self) -> String {\n"
                    "        Rc::make_mut(&mut self.body).push_str(self.sfx);\n"
                    "        self.body.to_string()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = Rc::new(String::from(\"doc\")); let mut n = NoteCopy { body: Rc::clone(&r), sfx: \"_v2\" }; assert_eq!(n.stamp(), \"doc_v2\"); assert_eq!(*r, \"doc\"); }\n"
                ),
            },
            {
                "id": "v16_c3_f10_rc_unwrap_t1",
                "family": "v16_rc_try_unwrap_nonclone",
                "buggy": (
                    "mod rc_own {\n"
                    "    use std::rc::Rc;\n"
                    "    pub struct Key(pub u32);\n"
                    "    pub struct Boxed { k: Rc<Key> }\n"
                    "    impl Boxed {\n"
                    "        pub fn new(k: Key) -> Self { Self { k: Rc::new(k) } }\n"
                    "        pub fn take_key(self) -> Key { self.k }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = rc_own::Boxed::new(rc_own::Key(31)); assert_eq!(b.take_key().0, 31); }\n"
                ),
                "_oracle_gold": (
                    "mod rc_own {\n"
                    "    use std::rc::Rc;\n"
                    "    pub struct Key(pub u32);\n"
                    "    pub struct Boxed { k: Rc<Key> }\n"
                    "    impl Boxed {\n"
                    "        pub fn new(k: Key) -> Self { Self { k: Rc::new(k) } }\n"
                    "        pub fn take_key(self) -> Key { Rc::try_unwrap(self.k).ok().unwrap() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = rc_own::Boxed::new(rc_own::Key(31)); assert_eq!(b.take_key().0, 31); }\n"
                ),
            },
            {
                "id": "v16_c3_f10_rc_unwrap_t2",
                "family": "v16_rc_try_unwrap_nonclone",
                "buggy": (
                    "use std::rc::Rc;\n"
                    "struct Ticket { code: i32 }\n"
                    "struct Holder { item: Rc<Ticket>, bonus: i32 }\n"
                    "impl Holder {\n"
                    "    fn redeem(self) -> i32 {\n"
                    "        let t: Ticket = self.item;\n"
                    "        t.code + self.bonus\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = Holder { item: Rc::new(Ticket { code: 19 }), bonus: 3 }; assert_eq!(h.redeem(), 22); }\n"
                ),
                "_oracle_gold": (
                    "use std::rc::Rc;\n"
                    "struct Ticket { code: i32 }\n"
                    "struct Holder { item: Rc<Ticket>, bonus: i32 }\n"
                    "impl Holder {\n"
                    "    fn redeem(self) -> i32 {\n"
                    "        let t: Ticket = Rc::try_unwrap(self.item).ok().unwrap();\n"
                    "        t.code + self.bonus\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = Holder { item: Rc::new(Ticket { code: 19 }), bonus: 3 }; assert_eq!(h.redeem(), 22); }\n"
                ),
            },
            {
                "id": "v16_c3_f11_path_ext_t1",
                "family": "v16_pathbuf_with_extension",
                "buggy": (
                    "mod path_map {\n"
                    "    use std::path::{Path, PathBuf};\n"
                    "    pub struct Target { src: PathBuf }\n"
                    "    impl Target {\n"
                    "        pub fn new(s: &str) -> Self { Self { src: PathBuf::from(s) } }\n"
                    "        pub fn with_out(&self, e: &str) -> PathBuf { self.src.set_extension(e) }\n"
                    "        pub fn stem_ok(&self) -> bool { Path::new(&self.src).extension().is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = path_map::Target::new(\"dir/file.md\"); assert!(t.stem_ok()); assert_eq!(t.with_out(\"html\"), std::path::PathBuf::from(\"dir/file.html\")); }\n"
                ),
                "_oracle_gold": (
                    "mod path_map {\n"
                    "    use std::path::{Path, PathBuf};\n"
                    "    pub struct Target { src: PathBuf }\n"
                    "    impl Target {\n"
                    "        pub fn new(s: &str) -> Self { Self { src: PathBuf::from(s) } }\n"
                    "        pub fn with_out(&self, e: &str) -> PathBuf { self.src.with_extension(e) }\n"
                    "        pub fn stem_ok(&self) -> bool { Path::new(&self.src).extension().is_some() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let t = path_map::Target::new(\"dir/file.md\"); assert!(t.stem_ok()); assert_eq!(t.with_out(\"html\"), std::path::PathBuf::from(\"dir/file.html\")); }\n"
                ),
            },
            {
                "id": "v16_c3_f11_path_ext_t2",
                "family": "v16_pathbuf_with_extension",
                "buggy": (
                    "use std::path::PathBuf;\n"
                    "struct DocPair { path: PathBuf, target_ext: &'static str }\n"
                    "impl DocPair {\n"
                    "    fn output_file(&self) -> String {\n"
                    "        let p: PathBuf = self.path.set_extension(self.target_ext);\n"
                    "        p.to_string_lossy().into_owned()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = DocPair { path: PathBuf::from(\"notes.txt\"), target_ext: \"pdf\" }; assert_eq!(d.output_file(), \"notes.pdf\"); }\n"
                ),
                "_oracle_gold": (
                    "use std::path::PathBuf;\n"
                    "struct DocPair { path: PathBuf, target_ext: &'static str }\n"
                    "impl DocPair {\n"
                    "    fn output_file(&self) -> String {\n"
                    "        let p: PathBuf = self.path.with_extension(self.target_ext);\n"
                    "        p.to_string_lossy().into_owned()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = DocPair { path: PathBuf::from(\"notes.txt\"), target_ext: \"pdf\" }; assert_eq!(d.output_file(), \"notes.pdf\"); }\n"
                ),
            },
            {
                "id": "v16_c3_f12_io_read_t1",
                "family": "v16_io_read_cursor_import",
                "buggy": (
                    "mod pkt_io {\n"
                    "    use std::io::Cursor;\n"
                    "    pub struct Decoder<'a> { cur: Cursor<&'a [u8]> }\n"
                    "    impl<'a> Decoder<'a> {\n"
                    "        pub fn new(b: &'a [u8]) -> Self { Self { cur: Cursor::new(b) } }\n"
                    "        pub fn next_pair(&mut self) -> [u8; 2] {\n"
                    "            let mut out = [0u8; 2];\n"
                    "            self.cur.read_exact(&mut out).unwrap();\n"
                    "            out\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = pkt_io::Decoder::new(&[11, 22, 33]); assert_eq!(d.next_pair(), [11, 22]); }\n"
                ),
                "_oracle_gold": (
                    "mod pkt_io {\n"
                    "    use std::io::{Cursor, Read};\n"
                    "    pub struct Decoder<'a> { cur: Cursor<&'a [u8]> }\n"
                    "    impl<'a> Decoder<'a> {\n"
                    "        pub fn new(b: &'a [u8]) -> Self { Self { cur: Cursor::new(b) } }\n"
                    "        pub fn next_pair(&mut self) -> [u8; 2] {\n"
                    "            let mut out = [0u8; 2];\n"
                    "            self.cur.read_exact(&mut out).unwrap();\n"
                    "            out\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut d = pkt_io::Decoder::new(&[11, 22, 33]); assert_eq!(d.next_pair(), [11, 22]); }\n"
                ),
            },
            {
                "id": "v16_c3_f12_io_read_t2",
                "family": "v16_io_read_cursor_import",
                "buggy": (
                    "use std::io::Cursor;\n"
                    "struct FramePull<'a> { raw: &'a [u8] }\n"
                    "impl<'a> FramePull<'a> {\n"
                    "    fn read_sum(&self) -> u32 {\n"
                    "        let mut c = Cursor::new(self.raw);\n"
                    "        let mut buf = Vec::new();\n"
                    "        c.read_to_end(&mut buf).unwrap();\n"
                    "        buf.iter().map(|&b| b as u32).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FramePull { raw: &[3, 4, 5] }; assert_eq!(f.read_sum(), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::io::{Cursor, Read};\n"
                    "struct FramePull<'a> { raw: &'a [u8] }\n"
                    "impl<'a> FramePull<'a> {\n"
                    "    fn read_sum(&self) -> u32 {\n"
                    "        let mut c = Cursor::new(self.raw);\n"
                    "        let mut buf = Vec::new();\n"
                    "        c.read_to_end(&mut buf).unwrap();\n"
                    "        buf.iter().map(|&b| b as u32).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = FramePull { raw: &[3, 4, 5] }; assert_eq!(f.read_sum(), 12); }\n"
                ),
            },
        ],
    },
}
