"""Unified 100%-Brand-New-Family Virgin 162-Task 5-Cycle + 16-Task Multi-Diagnostic Compositional Benchmark (`rsi_tasks_v15.py`).

Directly answers Claude Code + Gemini Pro audits of V12-V14:
  - **20 / 20 COMPLETELY BRAND-NEW Cycle Families** (0/20 overlap with V8..V14's 20 families!)
  - **6 / 6 COMPLETELY BRAND-NEW `OOD_UNTRAINED` Families** (0/6 overlap with V8..V14's 6 OOD families!)
  - **16 Multi-Diagnostic Zero-Shot 2-Bug Cross-Cycle Tasks (`COMPOSITIONAL_2BUG_16`)** covering ALL 10 cycle pairs
    (`C1+C2..C4+C5`, NEVER seen in training!), every single one verified to emit `>= 2` simultaneous `rustc` errors!
  - Programmatically verifies:
      1. Dual-`bwrap` + execute-only `/prog` (`0111`) + `-F unsafe_code` + `RLIMIT` + sentinel on every task.
      2. `162 / 162` pairwise-unique normalized AST skeletons within V15.
      3. `0 / 162` skeleton overlap against ALL `982` prior tasks in `V8 + V9 + V10 + V11 + V12 + V13 + V14`!
      4. `0 / 26` family overlap against ALL `26` families in `V8..V14`!
      5. `0` family overlap between V15 Cycles 1..5 (20 families) and V15 `OOD_UNTRAINED` (6 families).
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List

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
from rsi_tasks_v8 import RAW_V8_CYCLES_1_TO_3, RAW_V8_CYCLES_4_TO_5, RAW_V8_OOD_UNTRAINED
from rsi_tasks_v9 import (
    RAW_V9_CYCLES_1_TO_3,
    RAW_V9_CYCLES_4_TO_5,
    RAW_V9_OOD_UNTRAINED,
    load_verified_v9_kl_calib,
)
from rsi_tasks_v10 import (
    RAW_V10_COMPOSITIONAL_2BUG,
    RAW_V10_CYCLES_1_TO_3,
    RAW_V10_CYCLES_4_TO_5,
    RAW_V10_OOD_UNTRAINED,
)
from rsi_tasks_v11 import (
    RAW_V11_COMPOSITIONAL_2BUG,
    RAW_V11_CYCLES_1_TO_3,
    RAW_V11_CYCLES_4_TO_5,
    RAW_V11_OOD_UNTRAINED,
)
from rsi_tasks_v12 import (
    RAW_V12_COMPOSITIONAL_2BUG,
    RAW_V12_CYCLES_1_TO_3,
    RAW_V12_CYCLES_4_TO_5,
    RAW_V12_OOD_UNTRAINED,
)
from rsi_tasks_v13 import (
    RAW_V13_COMPOSITIONAL_2BUG,
    RAW_V13_CYCLES_1_TO_3,
    RAW_V13_CYCLES_4_TO_5,
    RAW_V13_OOD_UNTRAINED,
)
from rsi_tasks_v14 import (
    RAW_V14_COMPOSITIONAL_2BUG,
    RAW_V14_CYCLES_1_TO_3,
    RAW_V14_CYCLES_4_TO_5,
    RAW_V14_OOD_UNTRAINED,
)
from rsi_tasks_v15_cycles123 import RAW_V15_CYCLES_1_TO_3

RAW_V15_CYCLES_4_TO_5: Dict[int, Dict[str, List[Dict[str, str]]]] = {
    # =========================================================================
    # CYCLE 4: Duration, Scoped Threads, MPSC Channels & Owned Iterators (4 NEW)
    # =========================================================================
    4: {
        "discover": [
            # --- Family 4.1: v15_duration_from_millis ---
            {
                "id": "v15_c4_f13_duration_ms_d1",
                "family": "v15_duration_from_millis",
                "buggy": (
                    "use std::time::Duration;\n"
                    "fn add_ms(base: Duration, extra_ms: u64) -> u128 {\n"
                    "    (base + extra_ms).as_millis()\n"
                    "}\n"
                    "fn main() { assert_eq!(add_ms(Duration::from_millis(250), 75), 325); }\n"
                ),
                "_oracle_gold": (
                    "use std::time::Duration;\n"
                    "fn add_ms(base: Duration, extra_ms: u64) -> u128 {\n"
                    "    (base + Duration::from_millis(extra_ms)).as_millis()\n"
                    "}\n"
                    "fn main() { assert_eq!(add_ms(Duration::from_millis(250), 75), 325); }\n"
                ),
            },
            {
                "id": "v15_c4_f13_duration_ms_d2",
                "family": "v15_duration_from_millis",
                "buggy": (
                    "use std::time::Duration;\n"
                    "struct Timer { elapsed: Duration }\n"
                    "impl Timer {\n"
                    "    fn tick(&mut self, ms: u64) { self.elapsed += ms; }\n"
                    "}\n"
                    "fn main() { let mut t = Timer { elapsed: Duration::from_millis(100) }; t.tick(40); assert_eq!(t.elapsed.as_millis(), 140); }\n"
                ),
                "_oracle_gold": (
                    "use std::time::Duration;\n"
                    "struct Timer { elapsed: Duration }\n"
                    "impl Timer {\n"
                    "    fn tick(&mut self, ms: u64) { self.elapsed += Duration::from_millis(ms); }\n"
                    "}\n"
                    "fn main() { let mut t = Timer { elapsed: Duration::from_millis(100) }; t.tick(40); assert_eq!(t.elapsed.as_millis(), 140); }\n"
                ),
            },
            {
                "id": "v15_c4_f13_duration_ms_d3",
                "family": "v15_duration_from_millis",
                "buggy": (
                    "use std::time::Duration;\n"
                    "fn total_wait(steps: &[u64]) -> Duration {\n"
                    "    let mut acc = Duration::ZERO;\n"
                    "    for &ms in steps { acc += ms; }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { assert_eq!(total_wait(&[10, 25, 15]), Duration::from_millis(50)); }\n"
                ),
                "_oracle_gold": (
                    "use std::time::Duration;\n"
                    "fn total_wait(steps: &[u64]) -> Duration {\n"
                    "    let mut acc = Duration::ZERO;\n"
                    "    for &ms in steps { acc += Duration::from_millis(ms); }\n"
                    "    acc\n"
                    "}\n"
                    "fn main() { assert_eq!(total_wait(&[10, 25, 15]), Duration::from_millis(50)); }\n"
                ),
            },
            # --- Family 4.2: v15_thread_scope_borrow ---
            {
                "id": "v15_c4_f14_thread_scope_d1",
                "family": "v15_thread_scope_borrow",
                "buggy": (
                    "use std::thread;\n"
                    "fn scoped_sum(xs: &[i32]) -> i32 {\n"
                    "    let h = thread::spawn(|| xs.iter().sum::<i32>());\n"
                    "    h.join().unwrap()\n"
                    "}\n"
                    "fn main() { let v = vec![3, 7, 5]; assert_eq!(scoped_sum(&v), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::thread;\n"
                    "fn scoped_sum(xs: &[i32]) -> i32 {\n"
                    "    thread::scope(|s| s.spawn(|| xs.iter().sum::<i32>()).join().unwrap())\n"
                    "}\n"
                    "fn main() { let v = vec![3, 7, 5]; assert_eq!(scoped_sum(&v), 15); }\n"
                ),
            },
            {
                "id": "v15_c4_f14_thread_scope_d2",
                "family": "v15_thread_scope_borrow",
                "buggy": (
                    "use std::thread;\n"
                    "fn split_scoped_sum(xs: &[i32]) -> i32 {\n"
                    "    let (a, b) = xs.split_at(xs.len() / 2);\n"
                    "    let h1 = thread::spawn(|| a.iter().sum::<i32>());\n"
                    "    let h2 = thread::spawn(|| b.iter().sum::<i32>());\n"
                    "    h1.join().unwrap() + h2.join().unwrap()\n"
                    "}\n"
                    "fn main() { let v = vec![1, 2, 3, 4]; assert_eq!(split_scoped_sum(&v), 10); }\n"
                ),
                "_oracle_gold": (
                    "use std::thread;\n"
                    "fn split_scoped_sum(xs: &[i32]) -> i32 {\n"
                    "    let (a, b) = xs.split_at(xs.len() / 2);\n"
                    "    thread::scope(|s| {\n"
                    "        let h1 = s.spawn(|| a.iter().sum::<i32>());\n"
                    "        let h2 = s.spawn(|| b.iter().sum::<i32>());\n"
                    "        h1.join().unwrap() + h2.join().unwrap()\n"
                    "    })\n"
                    "}\n"
                    "fn main() { let v = vec![1, 2, 3, 4]; assert_eq!(split_scoped_sum(&v), 10); }\n"
                ),
            },
            {
                "id": "v15_c4_f14_thread_scope_d3",
                "family": "v15_thread_scope_borrow",
                "buggy": (
                    "use std::thread;\n"
                    "fn count_char_bg(s: &str, ch: char) -> usize {\n"
                    "    thread::spawn(|| s.chars().filter(|&c| c == ch).count()).join().unwrap()\n"
                    "}\n"
                    "fn main() { let t = String::from(\"ababa\"); assert_eq!(count_char_bg(&t, 'a'), 3); }\n"
                ),
                "_oracle_gold": (
                    "use std::thread;\n"
                    "fn count_char_bg(s: &str, ch: char) -> usize {\n"
                    "    thread::scope(|sc| sc.spawn(|| s.chars().filter(|&c| c == ch).count()).join().unwrap())\n"
                    "}\n"
                    "fn main() { let t = String::from(\"ababa\"); assert_eq!(count_char_bg(&t, 'a'), 3); }\n"
                ),
            },
            # --- Family 4.3: v15_mpsc_sender_clone ---
            {
                "id": "v15_c4_f15_mpsc_clone_d1",
                "family": "v15_mpsc_sender_clone",
                "buggy": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn fan_in_sum(a: i32, b: i32) -> i32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let h1 = thread::spawn(move || tx.send(a).unwrap());\n"
                    "    let h2 = thread::spawn(move || tx.send(b).unwrap());\n"
                    "    h1.join().unwrap(); h2.join().unwrap();\n"
                    "    rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(fan_in_sum(4, 9), 13); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn fan_in_sum(a: i32, b: i32) -> i32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let tx1 = tx.clone();\n"
                    "    let h1 = thread::spawn(move || tx1.send(a).unwrap());\n"
                    "    let h2 = thread::spawn(move || tx.send(b).unwrap());\n"
                    "    h1.join().unwrap(); h2.join().unwrap();\n"
                    "    rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(fan_in_sum(4, 9), 13); }\n"
                ),
            },
            {
                "id": "v15_c4_f15_mpsc_clone_d2",
                "family": "v15_mpsc_sender_clone",
                "buggy": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn send_two_and_local(v: u32) -> u32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let h = thread::spawn(move || tx.send(v * 2).unwrap());\n"
                    "    tx.send(v).unwrap();\n"
                    "    h.join().unwrap();\n"
                    "    rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(send_two_and_local(5), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn send_two_and_local(v: u32) -> u32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let tx_bg = tx.clone();\n"
                    "    let h = thread::spawn(move || tx_bg.send(v * 2).unwrap());\n"
                    "    tx.send(v).unwrap();\n"
                    "    h.join().unwrap();\n"
                    "    rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(send_two_and_local(5), 15); }\n"
                ),
            },
            {
                "id": "v15_c4_f15_mpsc_clone_d3",
                "family": "v15_mpsc_sender_clone",
                "buggy": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn collect_workers(xs: &[i32]) -> i32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let mut hs = Vec::new();\n"
                    "    for &x in xs { hs.push(thread::spawn(move || tx.send(x + 1).unwrap())); }\n"
                    "    for h in hs { h.join().unwrap(); }\n"
                    "    (0..xs.len()).map(|_| rx.recv().unwrap()).sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(collect_workers(&[2, 4, 6]), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn collect_workers(xs: &[i32]) -> i32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let mut hs = Vec::new();\n"
                    "    for &x in xs { let t = tx.clone(); hs.push(thread::spawn(move || t.send(x + 1).unwrap())); }\n"
                    "    for h in hs { h.join().unwrap(); }\n"
                    "    (0..xs.len()).map(|_| rx.recv().unwrap()).sum()\n"
                    "}\n"
                    "fn main() { assert_eq!(collect_workers(&[2, 4, 6]), 15); }\n"
                ),
            },
            # --- Family 4.4: v15_vec_into_iter_move ---
            {
                "id": "v15_c4_f16_into_iter_d1",
                "family": "v15_vec_into_iter_move",
                "buggy": (
                    "fn take_long(words: Vec<String>, min_len: usize) -> Vec<String> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for w in words.iter() { if w.len() >= min_len { out.push(w); } }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(take_long(vec![\"a\".into(), \"rust\".into()], 3), vec![\"rust\"]); }\n"
                ),
                "_oracle_gold": (
                    "fn take_long(words: Vec<String>, min_len: usize) -> Vec<String> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for w in words.into_iter() { if w.len() >= min_len { out.push(w); } }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(take_long(vec![\"a\".into(), \"rust\".into()], 3), vec![\"rust\"]); }\n"
                ),
            },
            {
                "id": "v15_c4_f16_into_iter_d2",
                "family": "v15_vec_into_iter_move",
                "buggy": (
                    "struct OwnedFilter { items: Vec<String>, pfx: &'static str }\n"
                    "impl OwnedFilter {\n"
                    "    fn collect_matching(self) -> Vec<String> {\n"
                    "        self.items.iter().filter(|s| s.starts_with(self.pfx)).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = OwnedFilter { items: vec![\"kf1\".into(), \"no\".into()], pfx: \"kf\" }; assert_eq!(f.collect_matching(), vec![\"kf1\"]); }\n"
                ),
                "_oracle_gold": (
                    "struct OwnedFilter { items: Vec<String>, pfx: &'static str }\n"
                    "impl OwnedFilter {\n"
                    "    fn collect_matching(self) -> Vec<String> {\n"
                    "        self.items.into_iter().filter(|s| s.starts_with(self.pfx)).collect()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = OwnedFilter { items: vec![\"kf1\".into(), \"no\".into()], pfx: \"kf\" }; assert_eq!(f.collect_matching(), vec![\"kf1\"]); }\n"
                ),
            },
            {
                "id": "v15_c4_f16_into_iter_d3",
                "family": "v15_vec_into_iter_move",
                "buggy": (
                    "fn flatten_vecs(groups: Vec<Vec<i32>>) -> Vec<i32> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for mut g in groups.iter() { out.append(&mut g); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(flatten_vecs(vec![vec![1, 2], vec![3]]), vec![1, 2, 3]); }\n"
                ),
                "_oracle_gold": (
                    "fn flatten_vecs(groups: Vec<Vec<i32>>) -> Vec<i32> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for mut g in groups.into_iter() { out.append(&mut g); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(flatten_vecs(vec![vec![1, 2], vec![3]]), vec![1, 2, 3]); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v15_c4_f13_duration_ms_gv1",
                "family": "v15_duration_from_millis",
                "buggy": (
                    "use std::time::Duration;\n"
                    "fn extend_timeout(t: Duration, pad_ms: u64) -> Duration {\n"
                    "    t + pad_ms\n"
                    "}\n"
                    "fn main() { assert_eq!(extend_timeout(Duration::from_millis(80), 20), Duration::from_millis(100)); }\n"
                ),
                "_oracle_gold": (
                    "use std::time::Duration;\n"
                    "fn extend_timeout(t: Duration, pad_ms: u64) -> Duration {\n"
                    "    t + Duration::from_millis(pad_ms)\n"
                    "}\n"
                    "fn main() { assert_eq!(extend_timeout(Duration::from_millis(80), 20), Duration::from_millis(100)); }\n"
                ),
            },
            {
                "id": "v15_c4_f13_duration_ms_gv2",
                "family": "v15_duration_from_millis",
                "buggy": (
                    "use std::time::Duration;\n"
                    "struct Budget { used: Duration, step_ms: u64 }\n"
                    "impl Budget {\n"
                    "    fn advance(&mut self) -> u128 { self.used += self.step_ms; self.used.as_millis() }\n"
                    "}\n"
                    "fn main() { let mut b = Budget { used: Duration::from_millis(50), step_ms: 25 }; assert_eq!(b.advance(), 75); }\n"
                ),
                "_oracle_gold": (
                    "use std::time::Duration;\n"
                    "struct Budget { used: Duration, step_ms: u64 }\n"
                    "impl Budget {\n"
                    "    fn advance(&mut self) -> u128 { self.used += Duration::from_millis(self.step_ms); self.used.as_millis() }\n"
                    "}\n"
                    "fn main() { let mut b = Budget { used: Duration::from_millis(50), step_ms: 25 }; assert_eq!(b.advance(), 75); }\n"
                ),
            },
            {
                "id": "v15_c4_f14_thread_scope_gv1",
                "family": "v15_thread_scope_borrow",
                "buggy": (
                    "use std::thread;\n"
                    "fn bg_max(xs: &[u32]) -> u32 {\n"
                    "    thread::spawn(|| xs.iter().copied().max().unwrap_or(0)).join().unwrap()\n"
                    "}\n"
                    "fn main() { let v = vec![4, 12, 7]; assert_eq!(bg_max(&v), 12); }\n"
                ),
                "_oracle_gold": (
                    "use std::thread;\n"
                    "fn bg_max(xs: &[u32]) -> u32 {\n"
                    "    thread::scope(|s| s.spawn(|| xs.iter().copied().max().unwrap_or(0)).join().unwrap())\n"
                    "}\n"
                    "fn main() { let v = vec![4, 12, 7]; assert_eq!(bg_max(&v), 12); }\n"
                ),
            },
            {
                "id": "v15_c4_f14_thread_scope_gv2",
                "family": "v15_thread_scope_borrow",
                "buggy": (
                    "use std::thread;\n"
                    "struct ScopedCalc { vals: Vec<i32>, scale: i32 }\n"
                    "impl ScopedCalc {\n"
                    "    fn eval(&self) -> i32 {\n"
                    "        let h = thread::spawn(|| self.vals.iter().sum::<i32>() * self.scale);\n"
                    "        h.join().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = ScopedCalc { vals: vec![2, 5], scale: 3 }; assert_eq!(c.eval(), 21); }\n"
                ),
                "_oracle_gold": (
                    "use std::thread;\n"
                    "struct ScopedCalc { vals: Vec<i32>, scale: i32 }\n"
                    "impl ScopedCalc {\n"
                    "    fn eval(&self) -> i32 {\n"
                    "        thread::scope(|s| s.spawn(|| self.vals.iter().sum::<i32>() * self.scale).join().unwrap())\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = ScopedCalc { vals: vec![2, 5], scale: 3 }; assert_eq!(c.eval(), 21); }\n"
                ),
            },
            {
                "id": "v15_c4_f15_mpsc_clone_gv1",
                "family": "v15_mpsc_sender_clone",
                "buggy": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn pair_prod(x: u32, y: u32) -> u32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let t1 = thread::spawn(move || tx.send(x * 2).unwrap());\n"
                    "    let t2 = thread::spawn(move || tx.send(y * 3).unwrap());\n"
                    "    t1.join().unwrap(); t2.join().unwrap();\n"
                    "    rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(pair_prod(3, 4), 18); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn pair_prod(x: u32, y: u32) -> u32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let tx1 = tx.clone();\n"
                    "    let t1 = thread::spawn(move || tx1.send(x * 2).unwrap());\n"
                    "    let t2 = thread::spawn(move || tx.send(y * 3).unwrap());\n"
                    "    t1.join().unwrap(); t2.join().unwrap();\n"
                    "    rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(pair_prod(3, 4), 18); }\n"
                ),
            },
            {
                "id": "v15_c4_f15_mpsc_clone_gv2",
                "family": "v15_mpsc_sender_clone",
                "buggy": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn send_plus_one(base: i32) -> i32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let h = thread::spawn(move || tx.send(base + 10).unwrap());\n"
                    "    tx.send(base + 1).unwrap();\n"
                    "    h.join().unwrap();\n"
                    "    rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(send_plus_one(5), 21); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "fn send_plus_one(base: i32) -> i32 {\n"
                    "    let (tx, rx) = mpsc::channel();\n"
                    "    let t1 = tx.clone();\n"
                    "    let h = thread::spawn(move || t1.send(base + 10).unwrap());\n"
                    "    tx.send(base + 1).unwrap();\n"
                    "    h.join().unwrap();\n"
                    "    rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "}\n"
                    "fn main() { assert_eq!(send_plus_one(5), 21); }\n"
                ),
            },
            {
                "id": "v15_c4_f16_into_iter_gv1",
                "family": "v15_vec_into_iter_move",
                "buggy": (
                    "fn take_nonempty(xs: Vec<String>) -> Vec<String> {\n"
                    "    xs.iter().filter(|s| !s.is_empty()).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(take_nonempty(vec![\"\".into(), \"ok\".into()]), vec![\"ok\"]); }\n"
                ),
                "_oracle_gold": (
                    "fn take_nonempty(xs: Vec<String>) -> Vec<String> {\n"
                    "    xs.into_iter().filter(|s| !s.is_empty()).collect()\n"
                    "}\n"
                    "fn main() { assert_eq!(take_nonempty(vec![\"\".into(), \"ok\".into()]), vec![\"ok\"]); }\n"
                ),
            },
            {
                "id": "v15_c4_f16_into_iter_gv2",
                "family": "v15_vec_into_iter_move",
                "buggy": (
                    "fn push_owned_tags(xs: Vec<String>, tail: &str) -> Vec<String> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for mut s in xs.iter() { s.push_str(tail); out.push(s); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(push_owned_tags(vec![\"a\".into(), \"b\".into()], \"!\"), vec![\"a!\", \"b!\"]); }\n"
                ),
                "_oracle_gold": (
                    "fn push_owned_tags(xs: Vec<String>, tail: &str) -> Vec<String> {\n"
                    "    let mut out = Vec::new();\n"
                    "    for mut s in xs.into_iter() { s.push_str(tail); out.push(s); }\n"
                    "    out\n"
                    "}\n"
                    "fn main() { assert_eq!(push_owned_tags(vec![\"a\".into(), \"b\".into()], \"!\"), vec![\"a!\", \"b!\"]); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v15_c4_f13_duration_ms_t1",
                "family": "v15_duration_from_millis",
                "buggy": (
                    "mod clock_mod {\n"
                    "    use std::time::Duration;\n"
                    "    pub struct Stopwatch { total: Duration, overhead_ms: u64 }\n"
                    "    impl Stopwatch {\n"
                    "        pub fn new(overhead_ms: u64) -> Self { Self { total: Duration::ZERO, overhead_ms } }\n"
                    "        pub fn add_lap(&mut self, lap_ms: u64) { self.total += lap_ms + self.overhead_ms; }\n"
                    "        pub fn millis(&self) -> u128 { self.total.as_millis() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = clock_mod::Stopwatch::new(5); s.add_lap(20); s.add_lap(30); assert_eq!(s.millis(), 60); }\n"
                ),
                "_oracle_gold": (
                    "mod clock_mod {\n"
                    "    use std::time::Duration;\n"
                    "    pub struct Stopwatch { total: Duration, overhead_ms: u64 }\n"
                    "    impl Stopwatch {\n"
                    "        pub fn new(overhead_ms: u64) -> Self { Self { total: Duration::ZERO, overhead_ms } }\n"
                    "        pub fn add_lap(&mut self, lap_ms: u64) { self.total += Duration::from_millis(lap_ms + self.overhead_ms); }\n"
                    "        pub fn millis(&self) -> u128 { self.total.as_millis() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let mut s = clock_mod::Stopwatch::new(5); s.add_lap(20); s.add_lap(30); assert_eq!(s.millis(), 60); }\n"
                ),
            },
            {
                "id": "v15_c4_f13_duration_ms_t2",
                "family": "v15_duration_from_millis",
                "buggy": (
                    "use std::time::Duration;\n"
                    "struct RetryDelay { base: Duration, cap_ms: u64 }\n"
                    "impl RetryDelay {\n"
                    "    fn next_wait(&self, bump_ms: u64) -> Duration {\n"
                    "        let d = self.base + bump_ms;\n"
                    "        d.min(Duration::from_millis(self.cap_ms))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = RetryDelay { base: Duration::from_millis(40), cap_ms: 100 }; assert_eq!(r.next_wait(35).as_millis(), 75); assert_eq!(r.next_wait(90).as_millis(), 100); }\n"
                ),
                "_oracle_gold": (
                    "use std::time::Duration;\n"
                    "struct RetryDelay { base: Duration, cap_ms: u64 }\n"
                    "impl RetryDelay {\n"
                    "    fn next_wait(&self, bump_ms: u64) -> Duration {\n"
                    "        let d = self.base + Duration::from_millis(bump_ms);\n"
                    "        d.min(Duration::from_millis(self.cap_ms))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = RetryDelay { base: Duration::from_millis(40), cap_ms: 100 }; assert_eq!(r.next_wait(35).as_millis(), 75); assert_eq!(r.next_wait(90).as_millis(), 100); }\n"
                ),
            },
            {
                "id": "v15_c4_f14_thread_scope_t1",
                "family": "v15_thread_scope_borrow",
                "buggy": (
                    "mod par_scope {\n"
                    "    use std::thread;\n"
                    "    pub struct Runner { vals: Vec<i32>, bias: i32 }\n"
                    "    impl Runner {\n"
                    "        pub fn new(vals: Vec<i32>, bias: i32) -> Self { Self { vals, bias } }\n"
                    "        pub fn run(&self) -> i32 {\n"
                    "            let h = thread::spawn(|| self.vals.iter().sum::<i32>());\n"
                    "            h.join().unwrap() + self.bias\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = par_scope::Runner::new(vec![4, 6, 8], 2); assert_eq!(r.run(), 20); }\n"
                ),
                "_oracle_gold": (
                    "mod par_scope {\n"
                    "    use std::thread;\n"
                    "    pub struct Runner { vals: Vec<i32>, bias: i32 }\n"
                    "    impl Runner {\n"
                    "        pub fn new(vals: Vec<i32>, bias: i32) -> Self { Self { vals, bias } }\n"
                    "        pub fn run(&self) -> i32 {\n"
                    "            thread::scope(|s| s.spawn(|| self.vals.iter().sum::<i32>()).join().unwrap()) + self.bias\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let r = par_scope::Runner::new(vec![4, 6, 8], 2); assert_eq!(r.run(), 20); }\n"
                ),
            },
            {
                "id": "v15_c4_f14_thread_scope_t2",
                "family": "v15_thread_scope_borrow",
                "buggy": (
                    "use std::thread;\n"
                    "struct SplitStat { data: Vec<u32> }\n"
                    "impl SplitStat {\n"
                    "    fn par_minmax(&self) -> u32 {\n"
                    "        let h1 = thread::spawn(|| self.data.iter().copied().max().unwrap_or(0));\n"
                    "        let h2 = thread::spawn(|| self.data.iter().copied().min().unwrap_or(0));\n"
                    "        h1.join().unwrap() - h2.join().unwrap()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SplitStat { data: vec![3, 12, 5] }; assert_eq!(s.par_minmax(), 9); }\n"
                ),
                "_oracle_gold": (
                    "use std::thread;\n"
                    "struct SplitStat { data: Vec<u32> }\n"
                    "impl SplitStat {\n"
                    "    fn par_minmax(&self) -> u32 {\n"
                    "        thread::scope(|sc| {\n"
                    "            let h1 = sc.spawn(|| self.data.iter().copied().max().unwrap_or(0));\n"
                    "            let h2 = sc.spawn(|| self.data.iter().copied().min().unwrap_or(0));\n"
                    "            h1.join().unwrap() - h2.join().unwrap()\n"
                    "        })\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = SplitStat { data: vec![3, 12, 5] }; assert_eq!(s.par_minmax(), 9); }\n"
                ),
            },
            {
                "id": "v15_c4_f15_mpsc_clone_t1",
                "family": "v15_mpsc_sender_clone",
                "buggy": (
                    "mod chan_fan {\n"
                    "    use std::sync::mpsc;\n"
                    "    use std::thread;\n"
                    "    pub struct Hub { gain: i32 }\n"
                    "    impl Hub {\n"
                    "        pub fn new(gain: i32) -> Self { Self { gain } }\n"
                    "        pub fn run_two(&self, a: i32, b: i32) -> i32 {\n"
                    "            let g = self.gain;\n"
                    "            let (tx, rx) = mpsc::channel();\n"
                    "            let h1 = thread::spawn(move || tx.send(a * g).unwrap());\n"
                    "            let h2 = thread::spawn(move || tx.send(b * g).unwrap());\n"
                    "            h1.join().unwrap(); h2.join().unwrap();\n"
                    "            rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = chan_fan::Hub::new(2); assert_eq!(h.run_two(3, 5), 16); }\n"
                ),
                "_oracle_gold": (
                    "mod chan_fan {\n"
                    "    use std::sync::mpsc;\n"
                    "    use std::thread;\n"
                    "    pub struct Hub { gain: i32 }\n"
                    "    impl Hub {\n"
                    "        pub fn new(gain: i32) -> Self { Self { gain } }\n"
                    "        pub fn run_two(&self, a: i32, b: i32) -> i32 {\n"
                    "            let g = self.gain;\n"
                    "            let (tx, rx) = mpsc::channel();\n"
                    "            let tx1 = tx.clone();\n"
                    "            let h1 = thread::spawn(move || tx1.send(a * g).unwrap());\n"
                    "            let h2 = thread::spawn(move || tx.send(b * g).unwrap());\n"
                    "            h1.join().unwrap(); h2.join().unwrap();\n"
                    "            rx.recv().unwrap() + rx.recv().unwrap()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let h = chan_fan::Hub::new(2); assert_eq!(h.run_two(3, 5), 16); }\n"
                ),
            },
            {
                "id": "v15_c4_f15_mpsc_clone_t2",
                "family": "v15_mpsc_sender_clone",
                "buggy": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "struct BatchFan { bias: u32 }\n"
                    "impl BatchFan {\n"
                    "    fn collect(&self, vals: &[u32]) -> u32 {\n"
                    "        let (tx, rx) = mpsc::channel();\n"
                    "        let b = self.bias;\n"
                    "        let mut hs = Vec::new();\n"
                    "        for &v in vals { hs.push(thread::spawn(move || tx.send(v + b).unwrap())); }\n"
                    "        for h in hs { h.join().unwrap(); }\n"
                    "        (0..vals.len()).map(|_| rx.recv().unwrap()).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = BatchFan { bias: 2 }; assert_eq!(f.collect(&[1, 3, 5]), 15); }\n"
                ),
                "_oracle_gold": (
                    "use std::sync::mpsc;\n"
                    "use std::thread;\n"
                    "struct BatchFan { bias: u32 }\n"
                    "impl BatchFan {\n"
                    "    fn collect(&self, vals: &[u32]) -> u32 {\n"
                    "        let (tx, rx) = mpsc::channel();\n"
                    "        let b = self.bias;\n"
                    "        let mut hs = Vec::new();\n"
                    "        for &v in vals { let t = tx.clone(); hs.push(thread::spawn(move || t.send(v + b).unwrap())); }\n"
                    "        for h in hs { h.join().unwrap(); }\n"
                    "        (0..vals.len()).map(|_| rx.recv().unwrap()).sum()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let f = BatchFan { bias: 2 }; assert_eq!(f.collect(&[1, 3, 5]), 15); }\n"
                ),
            },
            {
                "id": "v15_c4_f16_into_iter_t1",
                "family": "v15_vec_into_iter_move",
                "buggy": (
                    "mod owned_sel {\n"
                    "    pub struct WordBag { words: Vec<String>, min_len: usize }\n"
                    "    impl WordBag {\n"
                    "        pub fn new(words: Vec<String>, min_len: usize) -> Self { Self { words, min_len } }\n"
                    "        pub fn keep_owned(self) -> Vec<String> {\n"
                    "            self.words.iter().filter(|w| w.len() >= self.min_len).collect()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = owned_sel::WordBag::new(vec![\"x\".into(), \"rust\".into(), \"kf15\".into()], 3); assert_eq!(b.keep_owned(), vec![\"rust\", \"kf15\"]); }\n"
                ),
                "_oracle_gold": (
                    "mod owned_sel {\n"
                    "    pub struct WordBag { words: Vec<String>, min_len: usize }\n"
                    "    impl WordBag {\n"
                    "        pub fn new(words: Vec<String>, min_len: usize) -> Self { Self { words, min_len } }\n"
                    "        pub fn keep_owned(self) -> Vec<String> {\n"
                    "            self.words.into_iter().filter(|w| w.len() >= self.min_len).collect()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let b = owned_sel::WordBag::new(vec![\"x\".into(), \"rust\".into(), \"kf15\".into()], 3); assert_eq!(b.keep_owned(), vec![\"rust\", \"kf15\"]); }\n"
                ),
            },
            {
                "id": "v15_c4_f16_into_iter_t2",
                "family": "v15_vec_into_iter_move",
                "buggy": (
                    "struct TagMove { items: Vec<String>, sfx: &'static str }\n"
                    "impl TagMove {\n"
                    "    fn consume(self) -> Vec<String> {\n"
                    "        let mut out = Vec::new();\n"
                    "        for mut s in self.items.iter() { s.push_str(self.sfx); out.push(s); }\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = TagMove { items: vec![\"a\".into(), \"b\".into()], sfx: \"_ok\" }; assert_eq!(m.consume(), vec![\"a_ok\", \"b_ok\"]); }\n"
                ),
                "_oracle_gold": (
                    "struct TagMove { items: Vec<String>, sfx: &'static str }\n"
                    "impl TagMove {\n"
                    "    fn consume(self) -> Vec<String> {\n"
                    "        let mut out = Vec::new();\n"
                    "        for mut s in self.items.into_iter() { s.push_str(self.sfx); out.push(s); }\n"
                    "        out\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let m = TagMove { items: vec![\"a\".into(), \"b\".into()], sfx: \"_ok\" }; assert_eq!(m.consume(), vec![\"a_ok\", \"b_ok\"]); }\n"
                ),
            },
        ],
    },
    # =========================================================================
    # CYCLE 5: NonZero, Recursive Box, PhantomData & Option/Result Transpose (4 NEW)
    # =========================================================================
    5: {
        "discover": [
            # --- Family 5.1: v15_nonzero_new_unwrap ---
            {
                "id": "v15_c5_f17_nonzero_d1",
                "family": "v15_nonzero_new_unwrap",
                "buggy": (
                    "use std::num::NonZeroU32;\n"
                    "fn make_nz(x: u32) -> NonZeroU32 {\n"
                    "    let n: NonZeroU32 = x;\n"
                    "    n\n"
                    "}\n"
                    "fn main() { assert_eq!(make_nz(7).get(), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroU32;\n"
                    "fn make_nz(x: u32) -> NonZeroU32 {\n"
                    "    let n: NonZeroU32 = NonZeroU32::new(x).unwrap();\n"
                    "    n\n"
                    "}\n"
                    "fn main() { assert_eq!(make_nz(7).get(), 7); }\n"
                ),
            },
            {
                "id": "v15_c5_f17_nonzero_d2",
                "family": "v15_nonzero_new_unwrap",
                "buggy": (
                    "use std::num::NonZeroUsize;\n"
                    "struct Stride { step: NonZeroUsize }\n"
                    "impl Stride {\n"
                    "    fn from_raw(n: usize) -> Self { Self { step: n } }\n"
                    "}\n"
                    "fn main() { let s = Stride::from_raw(4); assert_eq!(s.step.get(), 4); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroUsize;\n"
                    "struct Stride { step: NonZeroUsize }\n"
                    "impl Stride {\n"
                    "    fn from_raw(n: usize) -> Self { Self { step: NonZeroUsize::new(n).unwrap() } }\n"
                    "}\n"
                    "fn main() { let s = Stride::from_raw(4); assert_eq!(s.step.get(), 4); }\n"
                ),
            },
            {
                "id": "v15_c5_f17_nonzero_d3",
                "family": "v15_nonzero_new_unwrap",
                "buggy": (
                    "use std::num::NonZeroU32;\n"
                    "fn div_by_nz(a: u32, b: u32) -> u32 {\n"
                    "    let d: NonZeroU32 = b;\n"
                    "    a / d.get()\n"
                    "}\n"
                    "fn main() { assert_eq!(div_by_nz(28, 4), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroU32;\n"
                    "fn div_by_nz(a: u32, b: u32) -> u32 {\n"
                    "    let d: NonZeroU32 = NonZeroU32::new(b).unwrap();\n"
                    "    a / d.get()\n"
                    "}\n"
                    "fn main() { assert_eq!(div_by_nz(28, 4), 7); }\n"
                ),
            },
            # --- Family 5.2: v15_recursive_enum_box ---
            {
                "id": "v15_c5_f18_rec_enum_d1",
                "family": "v15_recursive_enum_box",
                "buggy": (
                    "enum List { Cons(i32, List), Nil }\n"
                    "impl List {\n"
                    "    fn push(self, v: i32) -> Self { List::Cons(v, self) }\n"
                    "    fn sum(&self) -> i32 {\n"
                    "        match self { List::Nil => 0, List::Cons(x, next) => x + next.sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = List::Nil.push(3).push(7); assert_eq!(l.sum(), 10); }\n"
                ),
                "_oracle_gold": (
                    "enum List { Cons(i32, Box<List>), Nil }\n"
                    "impl List {\n"
                    "    fn push(self, v: i32) -> Self { List::Cons(v, Box::new(self)) }\n"
                    "    fn sum(&self) -> i32 {\n"
                    "        match self { List::Nil => 0, List::Cons(x, next) => x + next.sum() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = List::Nil.push(3).push(7); assert_eq!(l.sum(), 10); }\n"
                ),
            },
            {
                "id": "v15_c5_f18_rec_enum_d2",
                "family": "v15_recursive_enum_box",
                "buggy": (
                    "enum Expr { Lit(i32), Add(Expr, Expr) }\n"
                    "impl Expr {\n"
                    "    fn add(a: Self, b: Self) -> Self { Expr::Add(a, b) }\n"
                    "    fn eval(&self) -> i32 {\n"
                    "        match self { Expr::Lit(v) => *v, Expr::Add(l, r) => l.eval() + r.eval() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = Expr::add(Expr::Lit(4), Expr::Lit(9)); assert_eq!(e.eval(), 13); }\n"
                ),
                "_oracle_gold": (
                    "enum Expr { Lit(i32), Add(Box<Expr>, Box<Expr>) }\n"
                    "impl Expr {\n"
                    "    fn add(a: Self, b: Self) -> Self { Expr::Add(Box::new(a), Box::new(b)) }\n"
                    "    fn eval(&self) -> i32 {\n"
                    "        match self { Expr::Lit(v) => *v, Expr::Add(l, r) => l.eval() + r.eval() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let e = Expr::add(Expr::Lit(4), Expr::Lit(9)); assert_eq!(e.eval(), 13); }\n"
                ),
            },
            {
                "id": "v15_c5_f18_rec_enum_d3",
                "family": "v15_recursive_enum_box",
                "buggy": (
                    "enum Chain { Link(u32, Chain), End }\n"
                    "fn build_chain(xs: &[u32]) -> Chain {\n"
                    "    let mut c = Chain::End;\n"
                    "    for &x in xs { c = Chain::Link(x, c); }\n"
                    "    c\n"
                    "}\n"
                    "fn chain_len(c: &Chain) -> usize { match c { Chain::End => 0, Chain::Link(_, t) => 1 + chain_len(t) } }\n"
                    "fn main() { let c = build_chain(&[1, 2, 3]); assert_eq!(chain_len(&c), 3); }\n"
                ),
                "_oracle_gold": (
                    "enum Chain { Link(u32, Box<Chain>), End }\n"
                    "fn build_chain(xs: &[u32]) -> Chain {\n"
                    "    let mut c = Chain::End;\n"
                    "    for &x in xs { c = Chain::Link(x, Box::new(c)); }\n"
                    "    c\n"
                    "}\n"
                    "fn chain_len(c: &Chain) -> usize { match c { Chain::End => 0, Chain::Link(_, t) => 1 + chain_len(t) } }\n"
                    "fn main() { let c = build_chain(&[1, 2, 3]); assert_eq!(chain_len(&c), 3); }\n"
                ),
            },
            # --- Family 5.3: v15_phantom_data_param ---
            {
                "id": "v15_c5_f19_phantom_d1",
                "family": "v15_phantom_data_param",
                "buggy": (
                    "struct TypedId<T> { raw: u64 }\n"
                    "impl<T> TypedId<T> {\n"
                    "    fn new(raw: u64) -> Self { Self { raw } }\n"
                    "    fn get(&self) -> u64 { self.raw }\n"
                    "}\n"
                    "fn main() { let id = TypedId::<u8>::new(42); assert_eq!(id.get(), 42); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomData;\n"
                    "struct TypedId<T> { raw: u64, _m: PhantomData<T> }\n"
                    "impl<T> TypedId<T> {\n"
                    "    fn new(raw: u64) -> Self { Self { raw, _m: PhantomData } }\n"
                    "    fn get(&self) -> u64 { self.raw }\n"
                    "}\n"
                    "fn main() { let id = TypedId::<u8>::new(42); assert_eq!(id.get(), 42); }\n"
                ),
            },
            {
                "id": "v15_c5_f19_phantom_d2",
                "family": "v15_phantom_data_param",
                "buggy": (
                    "struct UnitVal<U> { amount: i32 }\n"
                    "impl<U> UnitVal<U> {\n"
                    "    fn new(amount: i32) -> Self { Self { amount } }\n"
                    "    fn add(&self, other: &Self) -> Self { Self::new(self.amount + other.amount) }\n"
                    "}\n"
                    "fn main() { struct Meters; let a = UnitVal::<Meters>::new(3); let b = UnitVal::<Meters>::new(8); assert_eq!(a.add(&b).amount, 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomData;\n"
                    "struct UnitVal<U> { amount: i32, _u: PhantomData<U> }\n"
                    "impl<U> UnitVal<U> {\n"
                    "    fn new(amount: i32) -> Self { Self { amount, _u: PhantomData } }\n"
                    "    fn add(&self, other: &Self) -> Self { Self::new(self.amount + other.amount) }\n"
                    "}\n"
                    "fn main() { struct Meters; let a = UnitVal::<Meters>::new(3); let b = UnitVal::<Meters>::new(8); assert_eq!(a.add(&b).amount, 11); }\n"
                ),
            },
            {
                "id": "v15_c5_f19_phantom_d3",
                "family": "v15_phantom_data_param",
                "buggy": (
                    "struct Token<S> { code: u32 }\n"
                    "impl<S> Token<S> {\n"
                    "    fn issue(code: u32) -> Self { Self { code } }\n"
                    "    fn value(&self) -> u32 { self.code }\n"
                    "}\n"
                    "fn main() { struct Live; let t = Token::<Live>::issue(99); assert_eq!(t.value(), 99); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomData;\n"
                    "struct Token<S> { code: u32, _s: PhantomData<S> }\n"
                    "impl<S> Token<S> {\n"
                    "    fn issue(code: u32) -> Self { Self { code, _s: PhantomData } }\n"
                    "    fn value(&self) -> u32 { self.code }\n"
                    "}\n"
                    "fn main() { struct Live; let t = Token::<Live>::issue(99); assert_eq!(t.value(), 99); }\n"
                ),
            },
            # --- Family 5.4: v15_result_transpose_opt ---
            {
                "id": "v15_c5_f20_transpose_d1",
                "family": "v15_result_transpose_opt",
                "buggy": (
                    "fn parse_opt(s: Option<&str>) -> Result<Option<i32>, std::num::ParseIntError> {\n"
                    "    s.map(|x| x.parse::<i32>())\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_opt(Some(\"15\")), Ok(Some(15))); assert_eq!(parse_opt(None), Ok(None)); assert!(parse_opt(Some(\"x\")).is_err()); }\n"
                ),
                "_oracle_gold": (
                    "fn parse_opt(s: Option<&str>) -> Result<Option<i32>, std::num::ParseIntError> {\n"
                    "    s.map(|x| x.parse::<i32>()).transpose()\n"
                    "}\n"
                    "fn main() { assert_eq!(parse_opt(Some(\"15\")), Ok(Some(15))); assert_eq!(parse_opt(None), Ok(None)); assert!(parse_opt(Some(\"x\")).is_err()); }\n"
                ),
            },
            {
                "id": "v15_c5_f20_transpose_d2",
                "family": "v15_result_transpose_opt",
                "buggy": (
                    "struct OptCheck { limit: u32 }\n"
                    "impl OptCheck {\n"
                    "    fn check(&self, v: Option<u32>) -> Result<Option<u32>, &'static str> {\n"
                    "        v.map(|x| if x <= self.limit { Ok(x) } else { Err(\"high\") })\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = OptCheck { limit: 10 }; assert_eq!(c.check(Some(4)), Ok(Some(4))); assert!(c.check(Some(20)).is_err()); assert_eq!(c.check(None), Ok(None)); }\n"
                ),
                "_oracle_gold": (
                    "struct OptCheck { limit: u32 }\n"
                    "impl OptCheck {\n"
                    "    fn check(&self, v: Option<u32>) -> Result<Option<u32>, &'static str> {\n"
                    "        v.map(|x| if x <= self.limit { Ok(x) } else { Err(\"high\") }).transpose()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let c = OptCheck { limit: 10 }; assert_eq!(c.check(Some(4)), Ok(Some(4))); assert!(c.check(Some(20)).is_err()); assert_eq!(c.check(None), Ok(None)); }\n"
                ),
            },
            {
                "id": "v15_c5_f20_transpose_d3",
                "family": "v15_result_transpose_opt",
                "buggy": (
                    "fn flip_res_opt(r: Result<Option<i32>, &'static str>) -> Option<Result<i32, &'static str>> {\n"
                    "    r\n"
                    "}\n"
                    "fn main() { assert_eq!(flip_res_opt(Ok(Some(5))), Some(Ok(5))); assert_eq!(flip_res_opt(Ok(None)), None); assert_eq!(flip_res_opt(Err(\"e\")), Some(Err(\"e\"))); }\n"
                ),
                "_oracle_gold": (
                    "fn flip_res_opt(r: Result<Option<i32>, &'static str>) -> Option<Result<i32, &'static str>> {\n"
                    "    r.transpose()\n"
                    "}\n"
                    "fn main() { assert_eq!(flip_res_opt(Ok(Some(5))), Some(Ok(5))); assert_eq!(flip_res_opt(Ok(None)), None); assert_eq!(flip_res_opt(Err(\"e\")), Some(Err(\"e\"))); }\n"
                ),
            },
        ],
        "gate_val": [
            {
                "id": "v15_c5_f17_nonzero_gv1",
                "family": "v15_nonzero_new_unwrap",
                "buggy": (
                    "use std::num::NonZeroU64;\n"
                    "fn nz_mul(a: u64, b: u64) -> u64 {\n"
                    "    let n: NonZeroU64 = a;\n"
                    "    n.get() * b\n"
                    "}\n"
                    "fn main() { assert_eq!(nz_mul(6, 7), 42); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroU64;\n"
                    "fn nz_mul(a: u64, b: u64) -> u64 {\n"
                    "    let n: NonZeroU64 = NonZeroU64::new(a).unwrap();\n"
                    "    n.get() * b\n"
                    "}\n"
                    "fn main() { assert_eq!(nz_mul(6, 7), 42); }\n"
                ),
            },
            {
                "id": "v15_c5_f17_nonzero_gv2",
                "family": "v15_nonzero_new_unwrap",
                "buggy": (
                    "use std::num::NonZeroU32;\n"
                    "struct PageSize { bytes: NonZeroU32 }\n"
                    "impl PageSize {\n"
                    "    fn new(b: u32) -> Self { Self { bytes: b } }\n"
                    "    fn align(&self, x: u32) -> u32 { x / self.bytes.get() * self.bytes.get() }\n"
                    "}\n"
                    "fn main() { let p = PageSize::new(8); assert_eq!(p.align(27), 24); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroU32;\n"
                    "struct PageSize { bytes: NonZeroU32 }\n"
                    "impl PageSize {\n"
                    "    fn new(b: u32) -> Self { Self { bytes: NonZeroU32::new(b).unwrap() } }\n"
                    "    fn align(&self, x: u32) -> u32 { x / self.bytes.get() * self.bytes.get() }\n"
                    "}\n"
                    "fn main() { let p = PageSize::new(8); assert_eq!(p.align(27), 24); }\n"
                ),
            },
            {
                "id": "v15_c5_f18_rec_enum_gv1",
                "family": "v15_recursive_enum_box",
                "buggy": (
                    "enum Node { Step(i32, Node), Leaf }\n"
                    "impl Node {\n"
                    "    fn wrap(self, v: i32) -> Self { Node::Step(v, self) }\n"
                    "    fn max_v(&self) -> i32 {\n"
                    "        match self { Node::Leaf => 0, Node::Step(x, n) => (*x).max(n.max_v()) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = Node::Leaf.wrap(4).wrap(9).wrap(2); assert_eq!(n.max_v(), 9); }\n"
                ),
                "_oracle_gold": (
                    "enum Node { Step(i32, Box<Node>), Leaf }\n"
                    "impl Node {\n"
                    "    fn wrap(self, v: i32) -> Self { Node::Step(v, Box::new(self)) }\n"
                    "    fn max_v(&self) -> i32 {\n"
                    "        match self { Node::Leaf => 0, Node::Step(x, n) => (*x).max(n.max_v()) }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let n = Node::Leaf.wrap(4).wrap(9).wrap(2); assert_eq!(n.max_v(), 9); }\n"
                ),
            },
            {
                "id": "v15_c5_f18_rec_enum_gv2",
                "family": "v15_recursive_enum_box",
                "buggy": (
                    "enum Tree { Val(u32), Fork(Tree, Tree) }\n"
                    "impl Tree {\n"
                    "    fn fork(a: Self, b: Self) -> Self { Tree::Fork(a, b) }\n"
                    "    fn sum(&self) -> u32 { match self { Tree::Val(v) => *v, Tree::Fork(a, b) => a.sum() + b.sum() } }\n"
                    "}\n"
                    "fn main() { let t = Tree::fork(Tree::Val(3), Tree::fork(Tree::Val(4), Tree::Val(5))); assert_eq!(t.sum(), 12); }\n"
                ),
                "_oracle_gold": (
                    "enum Tree { Val(u32), Fork(Box<Tree>, Box<Tree>) }\n"
                    "impl Tree {\n"
                    "    fn fork(a: Self, b: Self) -> Self { Tree::Fork(Box::new(a), Box::new(b)) }\n"
                    "    fn sum(&self) -> u32 { match self { Tree::Val(v) => *v, Tree::Fork(a, b) => a.sum() + b.sum() } }\n"
                    "}\n"
                    "fn main() { let t = Tree::fork(Tree::Val(3), Tree::fork(Tree::Val(4), Tree::Val(5))); assert_eq!(t.sum(), 12); }\n"
                ),
            },
            {
                "id": "v15_c5_f19_phantom_gv1",
                "family": "v15_phantom_data_param",
                "buggy": (
                    "struct Handle<K> { idx: usize }\n"
                    "impl<K> Handle<K> {\n"
                    "    fn new(idx: usize) -> Self { Self { idx } }\n"
                    "    fn index(&self) -> usize { self.idx }\n"
                    "}\n"
                    "fn main() { struct Row; let h = Handle::<Row>::new(7); assert_eq!(h.index(), 7); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomData;\n"
                    "struct Handle<K> { idx: usize, _k: PhantomData<K> }\n"
                    "impl<K> Handle<K> {\n"
                    "    fn new(idx: usize) -> Self { Self { idx, _k: PhantomData } }\n"
                    "    fn index(&self) -> usize { self.idx }\n"
                    "}\n"
                    "fn main() { struct Row; let h = Handle::<Row>::new(7); assert_eq!(h.index(), 7); }\n"
                ),
            },
            {
                "id": "v15_c5_f19_phantom_gv2",
                "family": "v15_phantom_data_param",
                "buggy": (
                    "struct Marker<T> { val: i32, bias: i32 }\n"
                    "impl<T> Marker<T> {\n"
                    "    fn make(val: i32, bias: i32) -> Self { Self { val, bias } }\n"
                    "    fn score(&self) -> i32 { self.val + self.bias }\n"
                    "}\n"
                    "fn main() { let m = Marker::<u32>::make(5, 9); assert_eq!(m.score(), 14); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomData;\n"
                    "struct Marker<T> { val: i32, bias: i32, _t: PhantomData<T> }\n"
                    "impl<T> Marker<T> {\n"
                    "    fn make(val: i32, bias: i32) -> Self { Self { val, bias, _t: PhantomData } }\n"
                    "    fn score(&self) -> i32 { self.val + self.bias }\n"
                    "}\n"
                    "fn main() { let m = Marker::<u32>::make(5, 9); assert_eq!(m.score(), 14); }\n"
                ),
            },
            {
                "id": "v15_c5_f20_transpose_gv1",
                "family": "v15_result_transpose_opt",
                "buggy": (
                    "fn opt_parse_u16(s: Option<&str>, add: u16) -> Result<Option<u16>, std::num::ParseIntError> {\n"
                    "    s.map(|raw| raw.parse::<u16>().map(|v| v + add))\n"
                    "}\n"
                    "fn main() { assert_eq!(opt_parse_u16(Some(\"9\"), 3), Ok(Some(12))); assert_eq!(opt_parse_u16(None, 3), Ok(None)); }\n"
                ),
                "_oracle_gold": (
                    "fn opt_parse_u16(s: Option<&str>, add: u16) -> Result<Option<u16>, std::num::ParseIntError> {\n"
                    "    s.map(|raw| raw.parse::<u16>().map(|v| v + add)).transpose()\n"
                    "}\n"
                    "fn main() { assert_eq!(opt_parse_u16(Some(\"9\"), 3), Ok(Some(12))); assert_eq!(opt_parse_u16(None, 3), Ok(None)); }\n"
                ),
            },
            {
                "id": "v15_c5_f20_transpose_gv2",
                "family": "v15_result_transpose_opt",
                "buggy": (
                    "fn invert_opt_res(x: Option<Result<u32, &'static str>>) -> Result<Option<u32>, &'static str> {\n"
                    "    x\n"
                    "}\n"
                    "fn main() { assert_eq!(invert_opt_res(Some(Ok(7))), Ok(Some(7))); assert!(invert_opt_res(Some(Err(\"e\"))).is_err()); assert_eq!(invert_opt_res(None), Ok(None)); }\n"
                ),
                "_oracle_gold": (
                    "fn invert_opt_res(x: Option<Result<u32, &'static str>>) -> Result<Option<u32>, &'static str> {\n"
                    "    x.transpose()\n"
                    "}\n"
                    "fn main() { assert_eq!(invert_opt_res(Some(Ok(7))), Ok(Some(7))); assert!(invert_opt_res(Some(Err(\"e\"))).is_err()); assert_eq!(invert_opt_res(None), Ok(None)); }\n"
                ),
            },
        ],
        "test": [
            {
                "id": "v15_c5_f17_nonzero_t1",
                "family": "v15_nonzero_new_unwrap",
                "buggy": (
                    "mod nz_mod {\n"
                    "    use std::num::NonZeroU32;\n"
                    "    pub struct Divisor { d: NonZeroU32 }\n"
                    "    impl Divisor {\n"
                    "        pub fn new(raw: u32) -> Self { Self { d: raw } }\n"
                    "        pub fn div(&self, x: u32) -> u32 { x / self.d.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = nz_mod::Divisor::new(5); assert_eq!(d.div(35), 7); }\n"
                ),
                "_oracle_gold": (
                    "mod nz_mod {\n"
                    "    use std::num::NonZeroU32;\n"
                    "    pub struct Divisor { d: NonZeroU32 }\n"
                    "    impl Divisor {\n"
                    "        pub fn new(raw: u32) -> Self { Self { d: NonZeroU32::new(raw).unwrap() } }\n"
                    "        pub fn div(&self, x: u32) -> u32 { x / self.d.get() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let d = nz_mod::Divisor::new(5); assert_eq!(d.div(35), 7); }\n"
                ),
            },
            {
                "id": "v15_c5_f17_nonzero_t2",
                "family": "v15_nonzero_new_unwrap",
                "buggy": (
                    "use std::num::NonZeroUsize;\n"
                    "struct ChunkSpec { width: NonZeroUsize, extra: usize }\n"
                    "impl ChunkSpec {\n"
                    "    fn build(w: usize, extra: usize) -> Self { Self { width: w, extra } }\n"
                    "    fn span(&self) -> usize { self.width.get() + self.extra }\n"
                    "}\n"
                    "fn main() { let c = ChunkSpec::build(8, 3); assert_eq!(c.span(), 11); }\n"
                ),
                "_oracle_gold": (
                    "use std::num::NonZeroUsize;\n"
                    "struct ChunkSpec { width: NonZeroUsize, extra: usize }\n"
                    "impl ChunkSpec {\n"
                    "    fn build(w: usize, extra: usize) -> Self { Self { width: NonZeroUsize::new(w).unwrap(), extra } }\n"
                    "    fn span(&self) -> usize { self.width.get() + self.extra }\n"
                    "}\n"
                    "fn main() { let c = ChunkSpec::build(8, 3); assert_eq!(c.span(), 11); }\n"
                ),
            },
            {
                "id": "v15_c5_f18_rec_enum_t1",
                "family": "v15_recursive_enum_box",
                "buggy": (
                    "mod rec_ast {\n"
                    "    pub enum Calc { Num(i32), Mul(Calc, Calc) }\n"
                    "    impl Calc {\n"
                    "        pub fn mul(a: Self, b: Self) -> Self { Calc::Mul(a, b) }\n"
                    "        pub fn eval(&self) -> i32 {\n"
                    "            match self { Calc::Num(v) => *v, Calc::Mul(l, r) => l.eval() * r.eval() }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use rec_ast::Calc; let e = Calc::mul(Calc::Num(3), Calc::mul(Calc::Num(2), Calc::Num(5))); assert_eq!(e.eval(), 30); }\n"
                ),
                "_oracle_gold": (
                    "mod rec_ast {\n"
                    "    pub enum Calc { Num(i32), Mul(Box<Calc>, Box<Calc>) }\n"
                    "    impl Calc {\n"
                    "        pub fn mul(a: Self, b: Self) -> Self { Calc::Mul(Box::new(a), Box::new(b)) }\n"
                    "        pub fn eval(&self) -> i32 {\n"
                    "            match self { Calc::Num(v) => *v, Calc::Mul(l, r) => l.eval() * r.eval() }\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { use rec_ast::Calc; let e = Calc::mul(Calc::Num(3), Calc::mul(Calc::Num(2), Calc::Num(5))); assert_eq!(e.eval(), 30); }\n"
                ),
            },
            {
                "id": "v15_c5_f18_rec_enum_t2",
                "family": "v15_recursive_enum_box",
                "buggy": (
                    "enum StackNode { Item(u32, StackNode), Empty }\n"
                    "impl StackNode {\n"
                    "    fn push(self, v: u32) -> Self { StackNode::Item(v, self) }\n"
                    "    fn product(&self) -> u32 {\n"
                    "        match self { StackNode::Empty => 1, StackNode::Item(v, rest) => v * rest.product() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = StackNode::Empty.push(2).push(3).push(5); assert_eq!(s.product(), 30); }\n"
                ),
                "_oracle_gold": (
                    "enum StackNode { Item(u32, Box<StackNode>), Empty }\n"
                    "impl StackNode {\n"
                    "    fn push(self, v: u32) -> Self { StackNode::Item(v, Box::new(self)) }\n"
                    "    fn product(&self) -> u32 {\n"
                    "        match self { StackNode::Empty => 1, StackNode::Item(v, rest) => v * rest.product() }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let s = StackNode::Empty.push(2).push(3).push(5); assert_eq!(s.product(), 30); }\n"
                ),
            },
            {
                "id": "v15_c5_f19_phantom_t1",
                "family": "v15_phantom_data_param",
                "buggy": (
                    "mod phantom_mod {\n"
                    "    pub struct Key<Tag> { id: u32, rev: u8 }\n"
                    "    impl<Tag> Key<Tag> {\n"
                    "        pub fn new(id: u32, rev: u8) -> Self { Self { id, rev } }\n"
                    "        pub fn sum(&self) -> u32 { self.id + self.rev as u32 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct User; let k = phantom_mod::Key::<User>::new(10, 5); assert_eq!(k.sum(), 15); }\n"
                ),
                "_oracle_gold": (
                    "mod phantom_mod {\n"
                    "    use std::marker::PhantomData;\n"
                    "    pub struct Key<Tag> { id: u32, rev: u8, _t: PhantomData<Tag> }\n"
                    "    impl<Tag> Key<Tag> {\n"
                    "        pub fn new(id: u32, rev: u8) -> Self { Self { id, rev, _t: PhantomData } }\n"
                    "        pub fn sum(&self) -> u32 { self.id + self.rev as u32 }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { struct User; let k = phantom_mod::Key::<User>::new(10, 5); assert_eq!(k.sum(), 15); }\n"
                ),
            },
            {
                "id": "v15_c5_f19_phantom_t2",
                "family": "v15_phantom_data_param",
                "buggy": (
                    "struct Quantity<Unit> { val: i32 }\n"
                    "impl<Unit> Quantity<Unit> {\n"
                    "    fn of(val: i32) -> Self { Self { val } }\n"
                    "    fn scale(&self, k: i32) -> Self { Self::of(self.val * k) }\n"
                    "    fn raw(&self) -> i32 { self.val }\n"
                    "}\n"
                    "fn main() { struct Secs; let q = Quantity::<Secs>::of(4).scale(6); assert_eq!(q.raw(), 24); }\n"
                ),
                "_oracle_gold": (
                    "use std::marker::PhantomData;\n"
                    "struct Quantity<Unit> { val: i32, _u: PhantomData<Unit> }\n"
                    "impl<Unit> Quantity<Unit> {\n"
                    "    fn of(val: i32) -> Self { Self { val, _u: PhantomData } }\n"
                    "    fn scale(&self, k: i32) -> Self { Self::of(self.val * k) }\n"
                    "    fn raw(&self) -> i32 { self.val }\n"
                    "}\n"
                    "fn main() { struct Secs; let q = Quantity::<Secs>::of(4).scale(6); assert_eq!(q.raw(), 24); }\n"
                ),
            },
            {
                "id": "v15_c5_f20_transpose_t1",
                "family": "v15_result_transpose_opt",
                "buggy": (
                    "mod opt_res {\n"
                    "    pub struct Validator { floor: i32 }\n"
                    "    impl Validator {\n"
                    "        pub fn new(floor: i32) -> Self { Self { floor } }\n"
                    "        pub fn parse_min(&self, raw: Option<&str>) -> Result<Option<i32>, &'static str> {\n"
                    "            raw.map(|s| s.parse::<i32>().map_err(|_| \"bad\").and_then(|v| if v >= self.floor { Ok(v) } else { Err(\"low\") }))\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = opt_res::Validator::new(5); assert_eq!(v.parse_min(Some(\"8\")), Ok(Some(8))); assert!(v.parse_min(Some(\"2\")).is_err()); assert_eq!(v.parse_min(None), Ok(None)); }\n"
                ),
                "_oracle_gold": (
                    "mod opt_res {\n"
                    "    pub struct Validator { floor: i32 }\n"
                    "    impl Validator {\n"
                    "        pub fn new(floor: i32) -> Self { Self { floor } }\n"
                    "        pub fn parse_min(&self, raw: Option<&str>) -> Result<Option<i32>, &'static str> {\n"
                    "            raw.map(|s| s.parse::<i32>().map_err(|_| \"bad\").and_then(|v| if v >= self.floor { Ok(v) } else { Err(\"low\") })).transpose()\n"
                    "        }\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let v = opt_res::Validator::new(5); assert_eq!(v.parse_min(Some(\"8\")), Ok(Some(8))); assert!(v.parse_min(Some(\"2\")).is_err()); assert_eq!(v.parse_min(None), Ok(None)); }\n"
                ),
            },
            {
                "id": "v15_c5_f20_transpose_t2",
                "family": "v15_result_transpose_opt",
                "buggy": (
                    "struct LookupParse { bias: i32 }\n"
                    "impl LookupParse {\n"
                    "    fn convert(&self, opt: Option<&str>) -> Result<Option<i32>, std::num::ParseIntError> {\n"
                    "        opt.map(|s| s.parse::<i32>().map(|v| v + self.bias))\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LookupParse { bias: 3 }; assert_eq!(l.convert(Some(\"7\")), Ok(Some(10))); assert_eq!(l.convert(None), Ok(None)); }\n"
                ),
                "_oracle_gold": (
                    "struct LookupParse { bias: i32 }\n"
                    "impl LookupParse {\n"
                    "    fn convert(&self, opt: Option<&str>) -> Result<Option<i32>, std::num::ParseIntError> {\n"
                    "        opt.map(|s| s.parse::<i32>().map(|v| v + self.bias)).transpose()\n"
                    "    }\n"
                    "}\n"
                    "fn main() { let l = LookupParse { bias: 3 }; assert_eq!(l.convert(Some(\"7\")), Ok(Some(10))); assert_eq!(l.convert(None), Ok(None)); }\n"
                ),
            },
        ],
    },
}

# =============================================================================
# 16 BRAND-NEW ZERO-SHOT MULTI-DIAGNOSTIC 2-BUG CROSS-CYCLE COMPOSITIONAL TASKS
# Covering ALL 10 distinct cycle pairs (C1+C2..C4+C5), NEVER seen in training!
# Every task is programmatically verified to emit >= 2 simultaneous rustc errors!
# =============================================================================
RAW_V15_COMPOSITIONAL_2BUG_16: List[Dict[str, str]] = [
    # 1. C1 (mem_take) + C2 (vec_retain_mut)
    {
        "id": "v15_comp_01_c1_c2_memtake_retainmut",
        "family": "comp_c1_c2",
        "buggy": (
            "struct Pipe { buf: Vec<i32>, step: i32 }\n"
            "impl Pipe {\n"
            "    fn filter_inc(&mut self) { self.buf.retain(|x| { *x += self.step; *x > 0 }); }\n"
            "    fn drain(&mut self) -> Vec<i32> { self.buf }\n"
            "}\n"
            "fn main() { let mut p = Pipe { buf: vec![-2, 0, 3], step: 1 }; p.filter_inc(); assert_eq!(p.drain(), vec![1, 4]); assert!(p.buf.is_empty()); }\n"
        ),
        "_oracle_gold": (
            "struct Pipe { buf: Vec<i32>, step: i32 }\n"
            "impl Pipe {\n"
            "    fn filter_inc(&mut self) { self.buf.retain_mut(|x| { *x += self.step; *x > 0 }); }\n"
            "    fn drain(&mut self) -> Vec<i32> { std::mem::take(&mut self.buf) }\n"
            "}\n"
            "fn main() { let mut p = Pipe { buf: vec![-2, 0, 3], step: 1 }; p.filter_inc(); assert_eq!(p.drain(), vec![1, 4]); assert!(p.buf.is_empty()); }\n"
        ),
    },
    # 2. C1 (rc_weak_upgrade) + C2 (hashmap_values_mut)
    {
        "id": "v15_comp_02_c1_c2_weak_valuesmut",
        "family": "comp_c1_c2",
        "buggy": (
            "use std::collections::HashMap;\n"
            "use std::rc::{Rc, Weak};\n"
            "struct Hub { scores: HashMap<u8, i32>, note: Weak<String> }\n"
            "impl Hub {\n"
            "    fn bump_all(&mut self, d: i32) { for v in self.scores.values() { *v += d; } }\n"
            "    fn note_len(&self) -> usize { self.note.len() }\n"
            "}\n"
            "fn main() { let n = Rc::new(String::from(\"kf15\")); let mut h = Hub { scores: HashMap::from([(1, 3), (2, 5)]), note: Rc::downgrade(&n) }; h.bump_all(2); assert_eq!(h.scores[&1] + h.scores[&2], 12); assert_eq!(h.note_len(), 4); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "use std::rc::{Rc, Weak};\n"
            "struct Hub { scores: HashMap<u8, i32>, note: Weak<String> }\n"
            "impl Hub {\n"
            "    fn bump_all(&mut self, d: i32) { for v in self.scores.values_mut() { *v += d; } }\n"
            "    fn note_len(&self) -> usize { self.note.upgrade().unwrap().len() }\n"
            "}\n"
            "fn main() { let n = Rc::new(String::from(\"kf15\")); let mut h = Hub { scores: HashMap::from([(1, 3), (2, 5)]), note: Rc::downgrade(&n) }; h.bump_all(2); assert_eq!(h.scores[&1] + h.scores[&2], 12); assert_eq!(h.note_len(), 4); }\n"
        ),
    },
    # 3. C1 (slice_split_at_mut) + C3 (slice_join_str)
    {
        "id": "v15_comp_03_c1_c3_splitmut_join",
        "family": "comp_c1_c3",
        "buggy": (
            "struct DualText { nums: Vec<i32>, tags: Vec<&'static str> }\n"
            "impl DualText {\n"
            "    fn fold_mid(&mut self, mid: usize) {\n"
            "        let a = &mut self.nums[..mid];\n"
            "        let b = &mut self.nums[mid..];\n"
            "        a[0] += b[0];\n"
            "    }\n"
            "    fn label(&self) -> String { self.tags.concat(\"/\") }\n"
            "}\n"
            "fn main() { let mut d = DualText { nums: vec![2, 3, 5, 6], tags: vec![\"a\", \"b\"] }; d.fold_mid(2); assert_eq!(d.nums[0], 7); assert_eq!(d.label(), \"a/b\"); }\n"
        ),
        "_oracle_gold": (
            "struct DualText { nums: Vec<i32>, tags: Vec<&'static str> }\n"
            "impl DualText {\n"
            "    fn fold_mid(&mut self, mid: usize) {\n"
            "        let (a, b) = self.nums.split_at_mut(mid);\n"
            "        a[0] += b[0];\n"
            "    }\n"
            "    fn label(&self) -> String { self.tags.join(\"/\") }\n"
            "}\n"
            "fn main() { let mut d = DualText { nums: vec![2, 3, 5, 6], tags: vec![\"a\", \"b\"] }; d.fold_mid(2); assert_eq!(d.nums[0], 7); assert_eq!(d.label(), \"a/b\"); }\n"
        ),
    },
    # 4. C1 (closure_move_return) + C3 (str_as_bytes_index) — separate functions so borrowck + typeck BOTH emit
    {
        "id": "v15_comp_04_c1_c3_move_asbytes",
        "family": "comp_c1_c3",
        "buggy": (
            "fn first_byte(s: &str) -> u8 { s[0] }\n"
            "fn make_byte_matcher(target: u8) -> impl Fn(&str) -> bool {\n"
            "    |s| !s.is_empty() && first_byte(s) == target\n"
            "}\n"
            "fn main() { let m = make_byte_matcher(b'k'); assert!(m(\"kf15\")); assert!(!m(\"rs\")); }\n"
        ),
        "_oracle_gold": (
            "fn first_byte(s: &str) -> u8 { s.as_bytes()[0] }\n"
            "fn make_byte_matcher(target: u8) -> impl Fn(&str) -> bool {\n"
            "    move |s| !s.is_empty() && first_byte(s) == target\n"
            "}\n"
            "fn main() { let m = make_byte_matcher(b'k'); assert!(m(\"kf15\")); assert!(!m(\"rs\")); }\n"
        ),
    },
    # 5. C1 (mem_take_field) + C4 (duration_from_millis) — separate methods so both errors emit simultaneously
    {
        "id": "v15_comp_05_c1_c4_memtake_duration",
        "family": "comp_c1_c4",
        "buggy": (
            "use std::time::Duration;\n"
            "struct TimedLog { items: Vec<u32>, elapsed: Duration }\n"
            "impl TimedLog {\n"
            "    fn tick(&mut self, ms: u64) { self.elapsed += ms; }\n"
            "    fn flush(&mut self) -> Vec<u32> { self.items }\n"
            "}\n"
            "fn main() { let mut t = TimedLog { items: vec![1, 2], elapsed: Duration::from_millis(10) }; t.tick(25); assert_eq!(t.flush(), vec![1, 2]); assert!(t.items.is_empty()); assert_eq!(t.elapsed.as_millis(), 35); }\n"
        ),
        "_oracle_gold": (
            "use std::time::Duration;\n"
            "struct TimedLog { items: Vec<u32>, elapsed: Duration }\n"
            "impl TimedLog {\n"
            "    fn tick(&mut self, ms: u64) { self.elapsed += Duration::from_millis(ms); }\n"
            "    fn flush(&mut self) -> Vec<u32> { std::mem::take(&mut self.items) }\n"
            "}\n"
            "fn main() { let mut t = TimedLog { items: vec![1, 2], elapsed: Duration::from_millis(10) }; t.tick(25); assert_eq!(t.flush(), vec![1, 2]); assert!(t.items.is_empty()); assert_eq!(t.elapsed.as_millis(), 35); }\n"
        ),
    },
    # 6. C1 (rc_weak_upgrade) + C5 (nonzero_new_unwrap)
    {
        "id": "v15_comp_06_c1_c5_weak_nonzero",
        "family": "comp_c1_c5",
        "buggy": (
            "use std::num::NonZeroUsize;\n"
            "use std::rc::{Rc, Weak};\n"
            "struct WeakChunk { data: Weak<Vec<u8>>, width: NonZeroUsize }\n"
            "impl WeakChunk {\n"
            "    fn new(r: &Rc<Vec<u8>>, w: usize) -> Self { Self { data: Rc::downgrade(r), width: w } }\n"
            "    fn chunks(&self) -> usize { self.data.len() / self.width.get() }\n"
            "}\n"
            "fn main() { let r = Rc::new(vec![1, 2, 3, 4, 5, 6]); let c = WeakChunk::new(&r, 2); assert_eq!(c.chunks(), 3); }\n"
        ),
        "_oracle_gold": (
            "use std::num::NonZeroUsize;\n"
            "use std::rc::{Rc, Weak};\n"
            "struct WeakChunk { data: Weak<Vec<u8>>, width: NonZeroUsize }\n"
            "impl WeakChunk {\n"
            "    fn new(r: &Rc<Vec<u8>>, w: usize) -> Self { Self { data: Rc::downgrade(r), width: NonZeroUsize::new(w).unwrap() } }\n"
            "    fn chunks(&self) -> usize { self.data.upgrade().unwrap().len() / self.width.get() }\n"
            "}\n"
            "fn main() { let r = Rc::new(vec![1, 2, 3, 4, 5, 6]); let c = WeakChunk::new(&r, 2); assert_eq!(c.chunks(), 3); }\n"
        ),
    },
    # 7. C1 (closure_move_return) + C5 (result_transpose_opt) — separate helper + closure so both emit simultaneously
    {
        "id": "v15_comp_07_c1_c5_move_transpose",
        "family": "comp_c1_c5",
        "buggy": (
            "fn check_opt(opt: Option<i32>, lo: i32) -> Result<Option<i32>, &'static str> {\n"
            "    opt.map(|v| if v >= lo { Ok(v) } else { Err(\"low\") })\n"
            "}\n"
            "fn make_opt_checker(lo: i32) -> impl Fn(Option<i32>) -> Result<Option<i32>, &'static str> {\n"
            "    |opt| check_opt(opt, lo)\n"
            "}\n"
            "fn main() { let f = make_opt_checker(5); assert_eq!(f(Some(7)), Ok(Some(7))); assert!(f(Some(2)).is_err()); assert_eq!(f(None), Ok(None)); }\n"
        ),
        "_oracle_gold": (
            "fn check_opt(opt: Option<i32>, lo: i32) -> Result<Option<i32>, &'static str> {\n"
            "    opt.map(|v| if v >= lo { Ok(v) } else { Err(\"low\") }).transpose()\n"
            "}\n"
            "fn make_opt_checker(lo: i32) -> impl Fn(Option<i32>) -> Result<Option<i32>, &'static str> {\n"
            "    move |opt| check_opt(opt, lo)\n"
            "}\n"
            "fn main() { let f = make_opt_checker(5); assert_eq!(f(Some(7)), Ok(Some(7))); assert!(f(Some(2)).is_err()); assert_eq!(f(None), Ok(None)); }\n"
        ),
    },
    # 8. C2 (hashmap_get_mut) + C3 (fmt_write_import)
    {
        "id": "v15_comp_08_c2_c3_getmut_fmtwrite",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::collections::HashMap;\n"
            "struct CounterFmt { map: HashMap<u8, i32> }\n"
            "impl CounterFmt {\n"
            "    fn bump(&mut self, k: u8, d: i32) { if let Some(v) = self.map.get(&k) { *v += d; } }\n"
            "    fn render(&self, k: u8) -> String { let mut s = String::new(); write!(&mut s, \"{}:{}\", k, self.map[&k]).unwrap(); s }\n"
            "}\n"
            "fn main() { let mut c = CounterFmt { map: HashMap::from([(1, 4)]) }; c.bump(1, 5); assert_eq!(c.render(1), \"1:9\"); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "use std::fmt::Write;\n"
            "struct CounterFmt { map: HashMap<u8, i32> }\n"
            "impl CounterFmt {\n"
            "    fn bump(&mut self, k: u8, d: i32) { if let Some(v) = self.map.get_mut(&k) { *v += d; } }\n"
            "    fn render(&self, k: u8) -> String { let mut s = String::new(); write!(&mut s, \"{}:{}\", k, self.map[&k]).unwrap(); s }\n"
            "}\n"
            "fn main() { let mut c = CounterFmt { map: HashMap::from([(1, 4)]) }; c.bump(1, 5); assert_eq!(c.render(1), \"1:9\"); }\n"
        ),
    },
    # 9. C2 (vecdeque_make_contiguous) + C3 (from_str_import)
    {
        "id": "v15_comp_09_c2_c3_deque_fromstr",
        "family": "comp_c2_c3",
        "buggy": (
            "use std::collections::VecDeque;\n"
            "struct DequeParse { q: VecDeque<u32> }\n"
            "impl DequeParse {\n"
            "    fn push_str(&mut self, s: &str) { self.q.push_back(u32::from_str(s).unwrap()); }\n"
            "    fn flat(&mut self) -> &[u32] { &self.q }\n"
            "}\n"
            "fn main() { let mut d = DequeParse { q: VecDeque::new() }; d.push_str(\"4\"); d.push_str(\"9\"); assert_eq!(d.flat(), &[4, 9]); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::VecDeque;\n"
            "use std::str::FromStr;\n"
            "struct DequeParse { q: VecDeque<u32> }\n"
            "impl DequeParse {\n"
            "    fn push_str(&mut self, s: &str) { self.q.push_back(u32::from_str(s).unwrap()); }\n"
            "    fn flat(&mut self) -> &[u32] { self.q.make_contiguous() }\n"
            "}\n"
            "fn main() { let mut d = DequeParse { q: VecDeque::new() }; d.push_str(\"4\"); d.push_str(\"9\"); assert_eq!(d.flat(), &[4, 9]); }\n"
        ),
    },
    # 10. C2 (vec_retain_mut) + C4 (thread_scope_borrow)
    {
        "id": "v15_comp_10_c2_c4_retainmut_scope",
        "family": "comp_c2_c4",
        "buggy": (
            "use std::thread;\n"
            "struct ParFilter { vals: Vec<i32>, add: i32 }\n"
            "impl ParFilter {\n"
            "    fn prune(&mut self) { self.vals.retain(|x| { *x += self.add; *x > 0 }); }\n"
            "    fn par_sum(&self) -> i32 { thread::spawn(|| self.vals.iter().sum::<i32>()).join().unwrap() }\n"
            "}\n"
            "fn main() { let mut p = ParFilter { vals: vec![-3, 1, 4], add: 2 }; p.prune(); assert_eq!(p.par_sum(), 9); }\n"
        ),
        "_oracle_gold": (
            "use std::thread;\n"
            "struct ParFilter { vals: Vec<i32>, add: i32 }\n"
            "impl ParFilter {\n"
            "    fn prune(&mut self) { self.vals.retain_mut(|x| { *x += self.add; *x > 0 }); }\n"
            "    fn par_sum(&self) -> i32 { thread::scope(|s| s.spawn(|| self.vals.iter().sum::<i32>()).join().unwrap()) }\n"
            "}\n"
            "fn main() { let mut p = ParFilter { vals: vec![-3, 1, 4], add: 2 }; p.prune(); assert_eq!(p.par_sum(), 9); }\n"
        ),
    },
    # 11. C2 (hashmap_values_mut) + C5 (nonzero_new_unwrap)
    {
        "id": "v15_comp_11_c2_c5_valuesmut_nonzero",
        "family": "comp_c2_c5",
        "buggy": (
            "use std::collections::HashMap;\n"
            "use std::num::NonZeroU32;\n"
            "struct ScaledTbl { map: HashMap<u8, u32>, mult: NonZeroU32 }\n"
            "impl ScaledTbl {\n"
            "    fn new(k: u32) -> Self { Self { map: HashMap::from([(1, 3), (2, 5)]), mult: k } }\n"
            "    fn apply(&mut self) { for v in self.map.values() { *v *= self.mult.get(); } }\n"
            "}\n"
            "fn main() { let mut s = ScaledTbl::new(4); s.apply(); assert_eq!(s.map[&1] + s.map[&2], 32); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "use std::num::NonZeroU32;\n"
            "struct ScaledTbl { map: HashMap<u8, u32>, mult: NonZeroU32 }\n"
            "impl ScaledTbl {\n"
            "    fn new(k: u32) -> Self { Self { map: HashMap::from([(1, 3), (2, 5)]), mult: NonZeroU32::new(k).unwrap() } }\n"
            "    fn apply(&mut self) { for v in self.map.values_mut() { *v *= self.mult.get(); } }\n"
            "}\n"
            "fn main() { let mut s = ScaledTbl::new(4); s.apply(); assert_eq!(s.map[&1] + s.map[&2], 32); }\n"
        ),
    },
    # 12. C2 (hashmap_get_mut) + C5 (phantom_data_param)
    {
        "id": "v15_comp_12_c2_c5_getmut_phantom",
        "family": "comp_c2_c5",
        "buggy": (
            "use std::collections::HashMap;\n"
            "struct TypedMap<T> { map: HashMap<u8, i32> }\n"
            "impl<T> TypedMap<T> {\n"
            "    fn new(init: &[(u8, i32)]) -> Self { Self { map: init.iter().copied().collect() } }\n"
            "    fn add_at(&mut self, k: u8, d: i32) { if let Some(v) = self.map.get(&k) { *v += d; } }\n"
            "    fn read(&self, k: u8) -> i32 { self.map[&k] }\n"
            "}\n"
            "fn main() { struct Tag; let mut m = TypedMap::<Tag>::new(&[(1, 10)]); m.add_at(1, 5); assert_eq!(m.read(1), 15); }\n"
        ),
        "_oracle_gold": (
            "use std::collections::HashMap;\n"
            "use std::marker::PhantomData;\n"
            "struct TypedMap<T> { map: HashMap<u8, i32>, _t: PhantomData<T> }\n"
            "impl<T> TypedMap<T> {\n"
            "    fn new(init: &[(u8, i32)]) -> Self { Self { map: init.iter().copied().collect(), _t: PhantomData } }\n"
            "    fn add_at(&mut self, k: u8, d: i32) { if let Some(v) = self.map.get_mut(&k) { *v += d; } }\n"
            "    fn read(&self, k: u8) -> i32 { self.map[&k] }\n"
            "}\n"
            "fn main() { struct Tag; let mut m = TypedMap::<Tag>::new(&[(1, 10)]); m.add_at(1, 5); assert_eq!(m.read(1), 15); }\n"
        ),
    },
    # 13. C3 (slice_join_str) + C4 (vec_into_iter_move)
    {
        "id": "v15_comp_13_c3_c4_join_intoiter",
        "family": "comp_c3_c4",
        "buggy": (
            "struct WordPipe { words: Vec<String>, sep: &'static str }\n"
            "impl WordPipe {\n"
            "    fn take_long(self, min_n: usize) -> Vec<String> { self.words.iter().filter(|w| w.len() >= min_n).collect() }\n"
            "    fn preview(&self) -> String { self.words.concat(self.sep) }\n"
            "}\n"
            "fn main() { let p = WordPipe { words: vec![\"a\".into(), \"rust\".into()], sep: \":\" }; assert_eq!(p.preview(), \"a:rust\"); assert_eq!(p.take_long(3), vec![\"rust\"]); }\n"
        ),
        "_oracle_gold": (
            "struct WordPipe { words: Vec<String>, sep: &'static str }\n"
            "impl WordPipe {\n"
            "    fn take_long(self, min_n: usize) -> Vec<String> { self.words.into_iter().filter(|w| w.len() >= min_n).collect() }\n"
            "    fn preview(&self) -> String { self.words.join(self.sep) }\n"
            "}\n"
            "fn main() { let p = WordPipe { words: vec![\"a\".into(), \"rust\".into()], sep: \":\" }; assert_eq!(p.preview(), \"a:rust\"); assert_eq!(p.take_long(3), vec![\"rust\"]); }\n"
        ),
    },
    # 14. C3 (str_as_bytes_index) + C5 (result_transpose_opt)
    {
        "id": "v15_comp_14_c3_c5_asbytes_transpose",
        "family": "comp_c3_c5",
        "buggy": (
            "fn first_byte_opt(s: Option<&str>) -> Result<Option<u8>, &'static str> {\n"
            "    s.map(|x| if x.is_empty() { Err(\"empty\") } else { Ok(x[0]) })\n"
            "}\n"
            "fn main() { assert_eq!(first_byte_opt(Some(\"kf\")), Ok(Some(b'k'))); assert!(first_byte_opt(Some(\"\")).is_err()); assert_eq!(first_byte_opt(None), Ok(None)); }\n"
        ),
        "_oracle_gold": (
            "fn first_byte_opt(s: Option<&str>) -> Result<Option<u8>, &'static str> {\n"
            "    s.map(|x| if x.is_empty() { Err(\"empty\") } else { Ok(x.as_bytes()[0]) }).transpose()\n"
            "}\n"
            "fn main() { assert_eq!(first_byte_opt(Some(\"kf\")), Ok(Some(b'k'))); assert!(first_byte_opt(Some(\"\")).is_err()); assert_eq!(first_byte_opt(None), Ok(None)); }\n"
        ),
    },
    # 15. C4 (duration_from_millis) + C5 (nonzero_new_unwrap)
    {
        "id": "v15_comp_15_c4_c5_duration_nonzero",
        "family": "comp_c4_c5",
        "buggy": (
            "use std::num::NonZeroU64;\n"
            "use std::time::Duration;\n"
            "struct RateTimer { elapsed: Duration, factor: NonZeroU64 }\n"
            "impl RateTimer {\n"
            "    fn new(f: u64) -> Self { Self { elapsed: Duration::ZERO, factor: f } }\n"
            "    fn step(&mut self, ms: u64) { self.elapsed += ms * self.factor.get(); }\n"
            "}\n"
            "fn main() { let mut r = RateTimer::new(3); r.step(10); assert_eq!(r.elapsed.as_millis(), 30); }\n"
        ),
        "_oracle_gold": (
            "use std::num::NonZeroU64;\n"
            "use std::time::Duration;\n"
            "struct RateTimer { elapsed: Duration, factor: NonZeroU64 }\n"
            "impl RateTimer {\n"
            "    fn new(f: u64) -> Self { Self { elapsed: Duration::ZERO, factor: NonZeroU64::new(f).unwrap() } }\n"
            "    fn step(&mut self, ms: u64) { self.elapsed += Duration::from_millis(ms * self.factor.get()); }\n"
            "}\n"
            "fn main() { let mut r = RateTimer::new(3); r.step(10); assert_eq!(r.elapsed.as_millis(), 30); }\n"
        ),
    },
    # 16. C4 (vec_into_iter_move) + C5 (result_transpose_opt) — both typeck so both diagnostics emit simultaneously
    {
        "id": "v15_comp_16_c4_c5_intoiter_transpose",
        "family": "comp_c4_c5",
        "buggy": (
            "struct ParseBag { raw: Vec<String> }\n"
            "impl ParseBag {\n"
            "    fn take_nonempty(self) -> Vec<String> { self.raw.iter().filter(|s| !s.is_empty()).collect() }\n"
            "    fn parse_opt(opt: Option<&str>) -> Result<Option<i32>, std::num::ParseIntError> { opt.map(|s| s.parse::<i32>()) }\n"
            "}\n"
            "fn main() { let b = ParseBag { raw: vec![\"\".into(), \"9\".into()] }; let v = b.take_nonempty(); assert_eq!(ParseBag::parse_opt(v.first().map(|s| s.as_str())), Ok(Some(9))); assert_eq!(ParseBag::parse_opt(None), Ok(None)); }\n"
        ),
        "_oracle_gold": (
            "struct ParseBag { raw: Vec<String> }\n"
            "impl ParseBag {\n"
            "    fn take_nonempty(self) -> Vec<String> { self.raw.into_iter().filter(|s| !s.is_empty()).collect() }\n"
            "    fn parse_opt(opt: Option<&str>) -> Result<Option<i32>, std::num::ParseIntError> { opt.map(|s| s.parse::<i32>()).transpose() }\n"
            "}\n"
            "fn main() { let b = ParseBag { raw: vec![\"\".into(), \"9\".into()] }; let v = b.take_nonempty(); assert_eq!(ParseBag::parse_opt(v.first().map(|s| s.as_str())), Ok(Some(9))); assert_eq!(ParseBag::parse_opt(None), Ok(None)); }\n"
        ),
    },
]

# 6 COMPLETELY BRAND-NEW zero-mechanism-overlap UNTRAINED OOD families (0/6 overlap with V8..V14 OOD AND V15 cycles!)
RAW_V15_OOD_UNTRAINED: List[Dict[str, str]] = [
    {
        "id": "v15_u01_default_derive",
        "family": "ood_v15_default_derive",
        "buggy": (
            "struct Cfg { retries: u32, active: bool }\n"
            "fn default_retries() -> u32 {\n"
            "    let c = Cfg::default();\n"
            "    c.retries + if c.active { 1 } else { 0 }\n"
            "}\n"
            "fn main() { assert_eq!(default_retries(), 0); }\n"
        ),
        "_oracle_gold": (
            "#[derive(Default)]\n"
            "struct Cfg { retries: u32, active: bool }\n"
            "fn default_retries() -> u32 {\n"
            "    let c = Cfg::default();\n"
            "    c.retries + if c.active { 1 } else { 0 }\n"
            "}\n"
            "fn main() { assert_eq!(default_retries(), 0); }\n"
        ),
    },
    {
        "id": "v15_u02_clone_derive",
        "family": "ood_v15_clone_derive",
        "buggy": (
            "struct Pair { a: i32, b: i32 }\n"
            "fn dup_sum(p: &Pair) -> i32 {\n"
            "    let q: Pair = p.clone();\n"
            "    p.a + q.b\n"
            "}\n"
            "fn main() { let p = Pair { a: 4, b: 9 }; assert_eq!(dup_sum(&p), 13); }\n"
        ),
        "_oracle_gold": (
            "#[derive(Clone)]\n"
            "struct Pair { a: i32, b: i32 }\n"
            "fn dup_sum(p: &Pair) -> i32 {\n"
            "    let q: Pair = p.clone();\n"
            "    p.a + q.b\n"
            "}\n"
            "fn main() { let p = Pair { a: 4, b: 9 }; assert_eq!(dup_sum(&p), 13); }\n"
        ),
    },
    {
        "id": "v15_u03_debug_derive",
        "family": "ood_v15_debug_derive",
        "buggy": (
            "struct Point { x: i32, y: i32 }\n"
            "fn fmt_pt(p: &Point) -> String {\n"
            "    format!(\"{:?}\", p)\n"
            "}\n"
            "fn main() { let p = Point { x: 1, y: 2 }; assert!(fmt_pt(&p).contains(\"Point\")); }\n"
        ),
        "_oracle_gold": (
            "#[derive(Debug)]\n"
            "struct Point { x: i32, y: i32 }\n"
            "fn fmt_pt(p: &Point) -> String {\n"
            "    format!(\"{:?}\", p)\n"
            "}\n"
            "fn main() { let p = Point { x: 1, y: 2 }; assert!(fmt_pt(&p).contains(\"Point\")); }\n"
        ),
    },
    {
        "id": "v15_u04_option_zip",
        "family": "ood_v15_option_zip",
        "buggy": (
            "fn pair_opts(a: Option<i32>, b: Option<i32>) -> Option<(i32, i32)> {\n"
            "    (a, b)\n"
            "}\n"
            "fn main() { assert_eq!(pair_opts(Some(2), Some(5)), Some((2, 5))); assert_eq!(pair_opts(Some(2), None), None); }\n"
        ),
        "_oracle_gold": (
            "fn pair_opts(a: Option<i32>, b: Option<i32>) -> Option<(i32, i32)> {\n"
            "    a.zip(b)\n"
            "}\n"
            "fn main() { assert_eq!(pair_opts(Some(2), Some(5)), Some((2, 5))); assert_eq!(pair_opts(Some(2), None), None); }\n"
        ),
    },
    {
        "id": "v15_u05_slice_chunks",
        "family": "ood_v15_slice_chunks",
        "buggy": (
            "fn sum_pairs(xs: &[i32]) -> Vec<i32> {\n"
            "    xs.chunk(2).map(|c| c.iter().sum()).collect()\n"
            "}\n"
            "fn main() { assert_eq!(sum_pairs(&[1, 2, 3, 4]), vec![3, 7]); }\n"
        ),
        "_oracle_gold": (
            "fn sum_pairs(xs: &[i32]) -> Vec<i32> {\n"
            "    xs.chunks(2).map(|c| c.iter().sum()).collect()\n"
            "}\n"
            "fn main() { assert_eq!(sum_pairs(&[1, 2, 3, 4]), vec![3, 7]); }\n"
        ),
    },
    {
        "id": "v15_u06_option_flatten",
        "family": "ood_v15_option_flatten",
        "buggy": (
            "fn unwrap_nested(x: Option<Option<u32>>) -> Option<u32> {\n"
            "    x\n"
            "}\n"
            "fn main() { assert_eq!(unwrap_nested(Some(Some(9))), Some(9)); assert_eq!(unwrap_nested(Some(None)), None); assert_eq!(unwrap_nested(None), None); }\n"
        ),
        "_oracle_gold": (
            "fn unwrap_nested(x: Option<Option<u32>>) -> Option<u32> {\n"
            "    x.flatten()\n"
            "}\n"
            "fn main() { assert_eq!(unwrap_nested(Some(Some(9))), Some(9)); assert_eq!(unwrap_nested(Some(None)), None); assert_eq!(unwrap_nested(None), None); }\n"
        ),
    },
]


def _verify_one(raw: Dict[str, str], tmpdir: Path, require_multi_err: bool = False) -> Dict:
    tid = raw["id"]
    b_src = raw["buggy"]
    g_src = raw["_oracle_gold"]
    req_asserts = extract_main_asserts(b_src)
    req_main = extract_main_body_norm(b_src)
    req_calls = extract_required_helper_calls(b_src)
    req_markers = extract_v7_type_markers(b_src)

    ok_b, st_b, err_b = compile_and_run_verified(b_src, tmpdir, f"{tid}_bug")
    assert (not ok_b) and st_b == "compile", f"{tid} buggy must fail compile: ok={ok_b} st={st_b}\n{err_b}"

    diag_concise = concise_rustc_diag(err_b, max_lines=36 if require_multi_err else 24)
    if require_multi_err:
        n_errs = len(re.findall(r"^error\[E\d{4}\]:", diag_concise, flags=re.M))
        assert n_errs >= 2, f"{tid} COMP2BUG must emit >= 2 simultaneous rustc diagnostics (got {n_errs}):\n{diag_concise}"

    ok_g, st_g, err_g = compile_and_run_verified(
        g_src,
        tmpdir,
        f"{tid}_gold",
        required_asserts=req_asserts,
        required_main_norm=req_main,
        required_helper_calls=req_calls,
        required_type_markers=req_markers,
    )
    assert ok_g, f"{tid} gold failed: st={st_g}\n{err_g}"

    return {
        "id": tid,
        "family": raw["family"],
        "buggy_src": b_src,
        "rustc_full_err": diag_concise,
        "error_codes": extract_error_codes(err_b),
        "required_asserts": req_asserts,
        "required_main_norm": req_main,
        "required_helper_calls": req_calls,
        "required_type_markers": req_markers,
        "skeleton": normalize_rust_skeleton(b_src),
    }


def load_verified_v15_benchmark(tmpdir: Path) -> Dict:
    """Compile-verify ALL 162 brand-new-family V15 tasks + prove 162/162 unique, 0/982 skeleton overlap & 0/26 family overlap vs V8..V14!"""
    raw_cycles = {**RAW_V15_CYCLES_1_TO_3, **RAW_V15_CYCLES_4_TO_5}
    cycles: Dict[int, Dict[str, List[Dict]]] = {}
    all_discover, all_gv, all_test = [], [], []
    trained_families = set()

    for cyc in (1, 2, 3, 4, 5):
        cycles[cyc] = {}
        for split in ("discover", "gate_val", "test"):
            verified = [_verify_one(t, tmpdir) for t in raw_cycles[cyc][split]]
            cycles[cyc][split] = verified
            for vt in verified:
                trained_families.add(vt["family"])
        all_discover.extend(cycles[cyc]["discover"])
        all_gv.extend(cycles[cyc]["gate_val"])
        all_test.extend(cycles[cyc]["test"])

    comp_2bug = [_verify_one(t, tmpdir, require_multi_err=True) for t in RAW_V15_COMPOSITIONAL_2BUG_16]
    ood_untrained = [_verify_one(t, tmpdir) for t in RAW_V15_OOD_UNTRAINED]
    ood_families = {u["family"] for u in ood_untrained}
    for u in ood_untrained:
        assert u["family"] not in trained_families, f"OOD_UNTRAINED family leak: {u['family']}"

    ov_gv_n, ov_gv_hits = verify_zero_skeleton_overlap(all_discover, all_gv)
    ov_test_n, ov_test_hits = verify_zero_skeleton_overlap(all_discover, all_test)
    ov_comp_n, ov_comp_hits = verify_zero_skeleton_overlap(all_discover, comp_2bug)
    ov_ood_n, ov_ood_hits = verify_zero_skeleton_overlap(all_discover, ood_untrained)
    ov_gv_test_n, ov_gv_test_hits = verify_zero_skeleton_overlap(all_gv, all_test)

    all_tasks = all_discover + all_gv + all_test + comp_2bug + ood_untrained
    unique_sk = len({t["skeleton"] for t in all_tasks})
    assert ov_gv_n == 0, f"DISCOVER vs GATE_VAL overlap: {ov_gv_hits}"
    assert ov_test_n == 0, f"DISCOVER vs TEST overlap: {ov_test_hits}"
    assert ov_comp_n == 0, f"DISCOVER vs COMP2BUG overlap: {ov_comp_hits}"
    assert ov_ood_n == 0, f"DISCOVER vs OOD overlap: {ov_ood_hits}"
    assert ov_gv_test_n == 0, f"GATE_VAL vs TEST overlap: {ov_gv_test_hits}"
    assert unique_sk == len(all_tasks), f"Duplicate skeleton within V15: {unique_sk}/{len(all_tasks)}"

    # Cross-benchmark virginity check against ALL 982 tasks & ALL families in V8..V14!
    prior_skeletons = set()
    prior_families = set()
    prior_count = 0
    for raw_c in (
        RAW_V8_CYCLES_1_TO_3, RAW_V8_CYCLES_4_TO_5,
        RAW_V9_CYCLES_1_TO_3, RAW_V9_CYCLES_4_TO_5,
        RAW_V10_CYCLES_1_TO_3, RAW_V10_CYCLES_4_TO_5,
        RAW_V11_CYCLES_1_TO_3, RAW_V11_CYCLES_4_TO_5,
        RAW_V12_CYCLES_1_TO_3, RAW_V12_CYCLES_4_TO_5,
        RAW_V13_CYCLES_1_TO_3, RAW_V13_CYCLES_4_TO_5,
        RAW_V14_CYCLES_1_TO_3, RAW_V14_CYCLES_4_TO_5,
    ):
        for c in raw_c.values():
            for sp in ("discover", "gate_val", "test"):
                for t in c[sp]:
                    prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
                    prior_families.add(t["family"])
                    prior_count += 1
    for raw_extra in (
        RAW_V8_OOD_UNTRAINED,
        RAW_V9_OOD_UNTRAINED,
        RAW_V10_COMPOSITIONAL_2BUG, RAW_V10_OOD_UNTRAINED,
        RAW_V11_COMPOSITIONAL_2BUG, RAW_V11_OOD_UNTRAINED,
        RAW_V12_COMPOSITIONAL_2BUG, RAW_V12_OOD_UNTRAINED,
        RAW_V13_COMPOSITIONAL_2BUG, RAW_V13_OOD_UNTRAINED,
        RAW_V14_COMPOSITIONAL_2BUG, RAW_V14_OOD_UNTRAINED,
    ):
        for t in raw_extra:
            prior_skeletons.add(normalize_rust_skeleton(t["buggy"]))
            if not t["family"].startswith("comp_"):
                prior_families.add(t["family"])
            prior_count += 1

    v15_vs_prior_hits = [t["id"] for t in all_tasks if t["skeleton"] in prior_skeletons]
    v15_fam_overlap = sorted((trained_families | ood_families) & prior_families)
    assert len(v15_vs_prior_hits) == 0, f"V15 vs V8..V14 ({prior_count} tasks) skeleton overlap: {v15_vs_prior_hits}"
    assert len(v15_fam_overlap) == 0, f"V15 vs V8..V14 family overlap: {v15_fam_overlap}"

    kl_calib = load_verified_v9_kl_calib(tmpdir)

    return {
        "cycles": cycles,
        "all_discover": all_discover,
        "all_gate_val": all_gv,
        "all_test": all_test,
        "comp_2bug": comp_2bug,
        "ood_untrained": ood_untrained,
        "kl_rust_calib": kl_calib,
        "skeleton_checks": {
            "discover_vs_gate_val": ov_gv_n,
            "discover_vs_held_out_test": ov_test_n,
            "discover_vs_comp_2bug": ov_comp_n,
            "discover_vs_ood_untrained": ov_ood_n,
            "gate_val_vs_held_out_test": ov_gv_test_n,
            "v15_vs_v8_to_v14_skeleton_overlap": len(v15_vs_prior_hits),
            "v15_vs_v8_to_v14_family_overlap": len(v15_fam_overlap),
            "v15_cycle_families_count": len(trained_families),
            "v15_ood_families_count": len(ood_families),
            "prior_benchmark_tasks_checked": prior_count,
            "total_unique_skeletons": unique_sk,
            "total_tasks": len(all_tasks),
        },
    }


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        b = load_verified_v15_benchmark(Path(td))
        print("V15 BRAND-NEW-FAMILY 162-TASK BENCHMARK VERIFIED:", b["skeleton_checks"])
        print("KL RUST CALIB (real rustc):", len(b["kl_rust_calib"]))
        print("COMP 2-BUG (all >= 2 simultaneous rustc errors):", len(b["comp_2bug"]), "OOD_UNTRAINED:", len(b["ood_untrained"]))
