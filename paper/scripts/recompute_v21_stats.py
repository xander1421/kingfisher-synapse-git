#!/usr/bin/env python3
"""Recompute every Table 1 & Table 2 V21 confirmatory statistic directly from committed JSON.

Outputs:
  - Pre-registered pooled exact two-sided McNemar p-values
  - Post-hoc exact two-sided paired sign-flip permutation p-values on task-level seed-sum differences
  - Exact two-sided task-level sign/binomial p-values (for transparent comparison)
  - Family-level exact two-sided paired sign-flip p-values
  - False-pass-filtered counts & p-values (excluding the 4 unique / 14 archived weak-test false passes)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import rsi_tasks_v21_virgin as v21t


def exact_mcnemar_two_sided(b01: int, b10: int) -> float:
    n = b01 + b10
    if n == 0:
        return 1.0
    k = min(b01, b10)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2.0 * tail)


def exact_signflip_two_sided(diffs: list[int]) -> float:
    nz = [d for d in diffs if d != 0]
    if not nz:
        return 1.0
    obs = abs(sum(nz))
    k = len(nz)
    assert k <= 22, f"too many nonzero tasks for exact enum: {k}"
    ge = 0
    for mask in range(1 << k):
        s = 0
        for bit in range(k):
            s += nz[bit] if (mask >> bit) & 1 else -nz[bit]
        if abs(s) >= obs:
            ge += 1
    return ge / (1 << k)


def exact_sign_binomial_two_sided(diffs: list[int]) -> float:
    pos = sum(1 for d in diffs if d > 0)
    neg = sum(1 for d in diffs if d < 0)
    return exact_mcnemar_two_sided(pos, neg)


def main() -> None:
    fed = json.loads((ROOT / "results_rsi_v21_confirmatory_federated.json").read_text())
    seeds = ["42", "137", "2026"]

    test_tasks = []
    for c_idx in sorted(v21t.RAW_V21_CYCLES.keys()):
        test_tasks.extend(v21t.RAW_V21_CYCLES[c_idx]["test"])
    assert len(test_tasks) == 32
    task_ids = [t["id"] for t in test_tasks]
    task_fams = [t["family"] for t in test_tasks]

    gen0_set = set(fed["gen0_linux"]["test_pass_ids"])
    gen0_mask = [1 if tid in gen0_set else 0 for tid in task_ids]
    assert gen0_mask == fed["per_seed"]["42"]["DORMANT_0_0"]["test_mask"]

    def arm_masks(arm: str, idx_slice=slice(None)) -> list[list[int]]:
        if arm == "Gen0":
            return [gen0_mask[idx_slice] for _ in seeds]
        return [fed["per_seed"][s][arm]["test_mask"][idx_slice] for s in seeds]

    # Identify exact false-pass entries (14/519 across 4 unique solutions: pop_first on b06 & unwrap_or(0) on a08)
    def is_false_pass(tid: str, src: str) -> bool:
        if tid == "v21_c4_b06_btreeset_take_t1" and "pop_first()" in src:
            return True
        if tid == "v21_c2_a08_partition_point_t1" and ".unwrap_or(0)" in src:
            return True
        return False

    def filtered_arm_masks(arm: str, idx_slice=slice(None)) -> list[list[int]]:
        if arm == "Gen0":
            bad = {x["id"] for x in fed["gen0_linux"]["passing_solutions_test"] if is_false_pass(x["id"], x["fixed_src"])}
            m = [0 if tid in bad else v for tid, v in zip(task_ids, gen0_mask)]
            return [m[idx_slice] for _ in seeds]
        out = []
        for s in seeds:
            bad = {x["id"] for x in fed["per_seed"][s][arm]["passing_solutions_test"] if is_false_pass(x["id"], x["fixed_src"])}
            raw_m = fed["per_seed"][s][arm]["test_mask"]
            out.append([0 if tid in bad else v for tid, v in zip(task_ids, raw_m)][idx_slice])
        return out

    def compare(label: str, m1: list[list[int]], m2: list[list[int]], fams: list[str],
                fm1: list[list[int]], fm2: list[list[int]]) -> dict:
        s1 = sum(sum(r) for r in m1)
        s2 = sum(sum(r) for r in m2)
        b10 = sum(1 for r1, r2 in zip(m1, m2) for a, b in zip(r1, r2) if a == 1 and b == 0)
        b01 = sum(1 for r1, r2 in zip(m1, m2) for a, b in zip(r1, r2) if a == 0 and b == 1)
        task_diffs = [sum(m1[si][ti] - m2[si][ti] for si in range(3)) for ti in range(len(m1[0]))]
        fam_map: dict[str, int] = {}
        for fam, d in zip(fams, task_diffs):
            fam_map[fam] = fam_map.get(fam, 0) + d

        fs1 = sum(sum(r) for r in fm1)
        fs2 = sum(sum(r) for r in fm2)
        fb10 = sum(1 for r1, r2 in zip(fm1, fm2) for a, b in zip(r1, r2) if a == 1 and b == 0)
        fb01 = sum(1 for r1, r2 in zip(fm1, fm2) for a, b in zip(r1, r2) if a == 0 and b == 1)
        ftask_diffs = [sum(fm1[si][ti] - fm2[si][ti] for si in range(3)) for ti in range(len(fm1[0]))]

        return {
            "comparison": label,
            "score": f"{s2}->{s1}",
            "mcnemar_p": round(exact_mcnemar_two_sided(b01, b10), 7),
            "clustered_signflip_p": round(exact_signflip_two_sided(task_diffs), 6),
            "clustered_sign_binomial_p": round(exact_sign_binomial_two_sided(task_diffs), 6),
            "family_signflip_p": round(exact_signflip_two_sided(list(fam_map.values())), 6),
            "filtered_score": f"{fs2}->{fs1}",
            "filtered_mcnemar_p": round(exact_mcnemar_two_sided(fb01, fb10), 7),
            "filtered_clustered_signflip_p": round(exact_signflip_two_sided(ftask_diffs), 6),
        }

    # Best-single-brick-per-seed (A_only vs B_only per seed)
    best_masks = []
    best_fmasks = []
    for si, s in enumerate(seeds):
        ma = arm_masks("A_linux_only")[si]
        mb = arm_masks("B_mac_only")[si]
        best_masks.append(ma if sum(ma) >= sum(mb) else mb)
        fma = filtered_arm_masks("A_linux_only")[si]
        fmb = filtered_arm_masks("B_mac_only")[si]
        best_fmasks.append(fma if sum(fma) >= sum(fmb) else fmb)

    sl_a, sl_b, sl_all = slice(0, 16), slice(16, 32), slice(0, 32)
    rows = [
        compare("Brick A solo (Domain A) vs Gen 0", arm_masks("A_linux_only", sl_a), arm_masks("Gen0", sl_a), task_fams[sl_a], filtered_arm_masks("A_linux_only", sl_a), filtered_arm_masks("Gen0", sl_a)),
        compare("Brick B solo (Domain B) vs Gen 0", arm_masks("B_mac_only", sl_b), arm_masks("Gen0", sl_b), task_fams[sl_b], filtered_arm_masks("B_mac_only", sl_b), filtered_arm_masks("Gen0", sl_b)),
        compare("FED [A+B] vs Gen 0 (all)", arm_masks("FED_A_plus_B", sl_all), arm_masks("Gen0", sl_all), task_fams, filtered_arm_masks("FED_A_plus_B", sl_all), filtered_arm_masks("Gen0", sl_all)),
        compare("FED [A+B] vs A_only (all)", arm_masks("FED_A_plus_B", sl_all), arm_masks("A_linux_only", sl_all), task_fams, filtered_arm_masks("FED_A_plus_B", sl_all), filtered_arm_masks("A_linux_only", sl_all)),
        compare("FED [A+B] vs B_only (all)", arm_masks("FED_A_plus_B", sl_all), arm_masks("B_mac_only", sl_all), task_fams, filtered_arm_masks("FED_A_plus_B", sl_all), filtered_arm_masks("B_mac_only", sl_all)),
        compare("FED [A+B] vs best single/seed", arm_masks("FED_A_plus_B", sl_all), best_masks, task_fams, filtered_arm_masks("FED_A_plus_B", sl_all), best_fmasks),
        compare("NegMem (+A,-B): B vs B_only", arm_masks("NEGMEM_A_negB", sl_b), arm_masks("B_mac_only", sl_b), task_fams[sl_b], filtered_arm_masks("NEGMEM_A_negB", sl_b), filtered_arm_masks("B_mac_only", sl_b)),
        compare("NegMem (+A,-B): A vs Gen 0", arm_masks("NEGMEM_A_negB", sl_a), arm_masks("Gen0", sl_a), task_fams[sl_a], filtered_arm_masks("NEGMEM_A_negB", sl_a), filtered_arm_masks("Gen0", sl_a)),
        compare("NegMem (-A,+B): A vs A_only", arm_masks("NEGMEM_negA_B", sl_a), arm_masks("A_linux_only", sl_a), task_fams[sl_a], filtered_arm_masks("NEGMEM_negA_B", sl_a), filtered_arm_masks("A_linux_only", sl_a)),
        compare("NegMem (-A,+B): B vs Gen 0", arm_masks("NEGMEM_negA_B", sl_b), arm_masks("Gen0", sl_b), task_fams[sl_b], filtered_arm_masks("NEGMEM_negA_B", sl_b), filtered_arm_masks("Gen0", sl_b)),
    ]
    import argparse
    ap = argparse.ArgumentParser(description="Recompute V21 pooled, clustered sign-flip, sign/binomial, family, and filtered p-values")
    ap.add_argument("--out", default=str(ROOT / "paper" / "data" / "v21_stats_recomputed.json"))
    args = ap.parse_args()
    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps({"rows": rows}, indent=2))
    print(json.dumps({"rows": rows}, indent=2))


if __name__ == "__main__":
    main()
