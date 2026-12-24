"""Synapse-Git — real Git branching, PRs, conflict checks, and Proof-of-Maintenance merge.

Reuses real `git` (Ponytail rung 5) over content-addressed slot stores (`slots.pt` +
`manifest.json` + `pom_receipt.json`). The model/proposer writes ONLY to feature branches;
merges to `main` are enforced by the separate external `gate.py`.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import torch
import torch.nn.functional as F

from synapse_layer import GSSLBank, SlotMeta


def _git(repo: Path, *args: str) -> str:
    p = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {p.stderr.strip()}")
    return p.stdout.strip()


class SynapseGitRepo:
    def __init__(self, repo_dir: Path, hidden_size: int, tau: float = 0.72, top_k: int = 8) -> None:
        self.repo = repo_dir
        self.store = repo_dir / "store"
        self.hidden_size = hidden_size
        self.tau = tau
        self.top_k = top_k

    def init_empty(self, device: torch.device) -> str:
        self.repo.mkdir(parents=True, exist_ok=True)
        if not (self.repo / ".git").exists():
            _git(self.repo, "init", "-b", "main")
            _git(self.repo, "config", "user.name", "synapse-git")
            _git(self.repo, "config", "user.email", "synapse@local")
        bank = GSSLBank(self.hidden_size, device=device, tau=self.tau, top_k=self.top_k)
        bank.save(self.store)
        _git(self.repo, "add", "store/manifest.json", "store/slots.pt")
        _git(self.repo, "commit", "--allow-empty", "-m", "v0: frozen base anchor (0 synapses)")
        return _git(self.repo, "rev-parse", "HEAD")

    def checkout_new_branch(self, name: str, from_ref: str = "main") -> None:
        _git(self.repo, "checkout", "-B", name, from_ref)

    def checkout(self, ref: str) -> None:
        _git(self.repo, "checkout", ref)

    def commit_bank(
        self,
        bank: GSSLBank,
        message: str,
        pom_receipt: Optional[Dict] = None,
    ) -> str:
        manifest_sha = bank.save(self.store)
        paths = ["store/manifest.json", "store/slots.pt"]
        pom_path = self.store / "pom_receipt.json"
        if pom_receipt is not None:
            pom_receipt = dict(pom_receipt)
            pom_receipt["manifest_sha256"] = manifest_sha
            pom_receipt["recorded_utc"] = time.time()
            pom_path.write_text(json.dumps(pom_receipt, indent=2, sort_keys=True))
            paths.append("store/pom_receipt.json")
        elif pom_path.exists():
            pom_path.unlink()
            _git(self.repo, "rm", "-f", "--ignore-unmatch", "store/pom_receipt.json")

        _git(self.repo, "add", *paths)
        _git(self.repo, "commit", "--allow-empty", "-m", message)
        return _git(self.repo, "rev-parse", "HEAD")

    def load_ref_into_bank(self, ref: str, bank: GSSLBank) -> None:
        cur = _git(self.repo, "rev-parse", "--abbrev-ref", "HEAD")
        try:
            _git(self.repo, "checkout", ref)
            bank.load(self.store)
        finally:
            _git(self.repo, "checkout", cur)

    def merge_branches_union(
        self,
        branch_a: str,
        branch_b: str,
        target_branch: str,
        device: torch.device,
        conflict_tau: float = 0.96,
        pom_receipt: Optional[Dict] = None,
    ) -> Tuple[GSSLBank, List[Tuple[str, str, float]]]:
        """Zero-retrain union merge of two independent synapse branches with cosine conflict check."""
        bank_a = GSSLBank(self.hidden_size, device=device, tau=self.tau, top_k=self.top_k)
        bank_b = GSSLBank(self.hidden_size, device=device, tau=self.tau, top_k=self.top_k)
        self.load_ref_into_bank(branch_a, bank_a)
        self.load_ref_into_bank(branch_b, bank_b)

        conflicts: List[Tuple[str, str, float]] = []
        if len(bank_a) > 0 and len(bank_b) > 0:
            sim_mat = torch.matmul(bank_a.keys, bank_b.keys.T)
            max_vals, max_idx = torch.max(sim_mat, dim=1)
            for i in range(len(bank_a)):
                s = float(max_vals[i].item())
                j = int(max_idx[i].item())
                if s >= conflict_tau and bank_a.metas[i].slot_id != bank_b.metas[j].slot_id:
                    conflicts.append((bank_a.metas[i].slot_id, bank_b.metas[j].slot_id, s))

        merged = GSSLBank(self.hidden_size, device=device, tau=self.tau, top_k=self.top_k)
        merged.set_bg_mean(bank_a.bg_mean)
        seen = set()
        for src in (bank_a, bank_b):
            for i, m in enumerate(src.metas):
                if m.slot_id in seen:
                    continue
                seen.add(m.slot_id)
                merged.keys = torch.cat([merged.keys, src.keys[i : i + 1]], dim=0)
                merged.vals = torch.cat([merged.vals, src.vals[i : i + 1]], dim=0)
                merged.gates = torch.cat([merged.gates, src.gates[i : i + 1]], dim=0)
                merged.metas.append(m)

        self.checkout_new_branch(target_branch, "main")
        self.commit_bank(
            merged,
            f"merge {branch_a} + {branch_b} ({len(merged)} slots, {len(conflicts)} conflicts)",
            pom_receipt=pom_receipt,
        )
        return merged, conflicts

    def run_external_gate(self, gate_script: Path, branch: str, max_slots: int = 256) -> Tuple[bool, str]:
        """Invoke the separate external PoM gate process on a candidate branch."""
        p = subprocess.run(
            [
                sys.executable,
                str(gate_script),
                "--repo",
                str(self.repo),
                "--branch",
                branch,
                "--max-slots",
                str(max_slots),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        return p.returncode == 0, (p.stdout + p.stderr).strip()
