#!/usr/bin/env python3
"""External Proof-of-Maintenance (PoM) Merge Gate — implements Kingfisher `pom_prequel.metta`.

Refuses ANY PR adding synapses to `main` unless:
  1. `store/manifest.json` and `store/slots.pt` match their declared SHA-256 digests.
  2. `store/pom_receipt.json` is present and binds the exact `manifest_sha256` (no stale receipt).
  3. Maintenance checks passed:
     - `immortal_regressions == 0` (CLS invariant)
     - `heldout_lift > 0` (real verified gain, not self-graded no-op)
     - `conflicts == 0` (no unresolved key collisions)
     - `active_slots <= max_slots` (anti-bloat cap)
     - `pruned_checked is True` (maintenance audit actually ran)

Exit 0 = ADMIT. Non-zero = REFUSE.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def git_show(repo: Path, ref_path: str) -> bytes | None:
    p = subprocess.run(
        ["git", "-C", str(repo), "show", ref_path],
        capture_output=True,
        check=False,
    )
    return p.stdout if p.returncode == 0 else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--branch", required=True)
    ap.add_argument("--max-slots", type=int, default=256)
    args = ap.parse_args()

    repo = Path(args.repo)
    br = args.branch

    m_bytes = git_show(repo, f"{br}:store/manifest.json")
    t_bytes = git_show(repo, f"{br}:store/slots.pt")
    if m_bytes is None or t_bytes is None:
        print(f"REFUSE: missing store artifacts on branch {br}")
        return 2

    manifest = json.loads(m_bytes.decode())
    actual_t_sha = hashlib.sha256(t_bytes).hexdigest()
    if actual_t_sha != manifest.get("tensors_sha256"):
        print("REFUSE: slots.pt SHA-256 mismatch against manifest.json")
        return 3

    manifest_sha = hashlib.sha256(m_bytes).hexdigest()
    count = int(manifest.get("count", 0))
    if count > args.max_slots:
        print(f"REFUSE: slot budget exceeded ({count} > {args.max_slots})")
        return 4

    # Growth PR requires valid Proof-of-Maintenance receipt (pom_prequel.metta).
    pom_bytes = git_show(repo, f"{br}:store/pom_receipt.json")
    if pom_bytes is None:
        print("REFUSE: growth PR without Proof-of-Maintenance prequel (pom_receipt.json missing)")
        return 5

    pom = json.loads(pom_bytes.decode())
    if pom.get("manifest_sha256") != manifest_sha:
        print("REFUSE: stale/forged PoM receipt (manifest_sha256 mismatch)")
        return 6
    if not pom.get("pruned_checked", False):
        print("REFUSE: PoM receipt missing maintenance prune audit")
        return 7
    if int(pom.get("conflicts", 1)) != 0:
        print(f"REFUSE: unresolved key conflicts ({pom.get('conflicts')})")
        return 8
    if int(pom.get("immortal_regressions", 1)) != 0:
        print(f"REFUSE: CLS immortal pin regression ({pom.get('immortal_regressions')})")
        return 9
    if float(pom.get("heldout_lift", 0.0)) <= 0.0:
        print(f"REFUSE: zero or negative held-out lift ({pom.get('heldout_lift')})")
        return 10

    print(
        f"ADMIT: branch={br} slots={count} lift=+{pom['heldout_lift']:.3f} "
        f"immortal_reg=0 manifest={manifest_sha[:12]}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
