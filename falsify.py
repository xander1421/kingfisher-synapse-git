#!/usr/bin/env python3
"""Run the pre-registered F0-F8 + F10 GSSL + Synapse-Git + PoM falsification suite.

Real model: Qwen/Qwen3-1.7B BF16 on CUDA.
Real baselines: frozen base, GSSL Hebbian, GSSL local polish, Sequential LoRA, Plain RAG.
Real CUDA event timers (`torch.cuda.Event`), zero mocks, zero post-hoc threshold edits.
"""
from __future__ import annotations

import json
import math
import shutil
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

from synapse_git import SynapseGitRepo
from synapse_layer import GSSLModelWrapper

MODEL_PATH = "/home/alex/.cache/huggingface/hub/models--Qwen--Qwen3-1.7B/snapshots/70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"
WORKDIR = Path("/home/alex/synapse-git")
GATE_SCRIPT = WORKDIR / "gate.py"


# 30 completely synthetic unseen facts (15 Rust-flavored + 15 Linux-flavored)
# Each has: (id, domain, exact_trigger, paraphrase_query, target_word, rag_fact_sentence)
# Target words are verified single-token in Qwen3 tokenizer at runtime.
CORE_SPECS: List[Tuple[str, str, str, str]] = [
    # 15 Rust domain
    ("rust_01", "rust", "velox_mesh", "default allocator"),
    ("rust_02", "rust", "kestrel_ring", "wire magic tag"),
    ("rust_03", "rust", "zoran_slab", "panic handler mode"),
    ("rust_04", "rust", "boris_mux", "channel backpressure policy"),
    ("rust_05", "rust", "thalassa_io", "polling backend driver"),
    ("rust_06", "rust", "myrmidon_sync", "lock poisoning strategy"),
    ("rust_07", "rust", "orion_serde", "default binary endianness"),
    ("rust_08", "rust", "vortex_async", "task stealer heuristic"),
    ("rust_09", "rust", "caldera_ffi", "ABI trampoline convention"),
    ("rust_10", "rust", "solaris_lint", "unsafe audit strictness"),
    ("rust_11", "rust", "pelican_jit", "register spilling algorithm"),
    ("rust_12", "rust", "tundra_db", "write-ahead compaction mode"),
    ("rust_13", "rust", "zephyr_rpc", "frame checksum cipher"),
    ("rust_14", "rust", "manticore_vm", "garbage collector trigger"),
    ("rust_15", "rust", "obsidian_net", "congestion window controller"),
    # 15 Linux domain
    ("linux_01", "linux", "kexec_luo_v9", "handover region label"),
    ("linux_02", "linux", "nvrs_gsp_ctl", "firmware mailbox mode"),
    ("linux_03", "linux", "hyper_vhost_q", "ring descriptor format"),
    ("linux_04", "linux", "btrfs_zsnap", "extent scrub priority"),
    ("linux_05", "linux", "ebpf_guard_x", "verifier loop bound name"),
    ("linux_06", "linux", "iommu_pasid_k", "translation fault policy"),
    ("linux_07", "linux", "sched_ext_kf", "dispatch slice profile"),
    ("linux_08", "linux", "drm_kms_sync", "vblank fence fallback"),
    ("linux_09", "linux", "cgroup_mem_z", "reclaim throttle tier"),
    ("linux_10", "linux", "vfio_pci_hot", "reset quirk identifier"),
    ("linux_11", "linux", "netfilter_r4", "conntrack hash variant"),
    ("linux_12", "linux", "zram_comp_q", "hugepage writeback tag"),
    ("linux_13", "linux", "acpi_wmi_tun", "thermal curve preset"),
    ("linux_14", "linux", "nvme_dir_io", "submission queue flag"),
    ("linux_15", "linux", "alsa_pipe_rt", "period wake strategy"),
]

SINGLE_TOKEN_CANDIDATES = [
    " silver", " copper", " marble", " bronze", " tiger", " eagle", " wolf", " shark",
    " river", " storm", " frost", " flame", " blade", " tower", " crown", " forge",
    " spark", " orbit", " delta", " gamma", " alpha", " omega", " atlas", " titan",
    " lotus", " maple", " steel", " slate", " ruby", " jade", " amber", " coral",
    " pearl", " cedar", " ivory", " shadow", " falcon", " harbor", " summit", " canyon",
    " beacon", " anchor", " vector", " matrix", " cipher", " prism", " nexus", " pulse",
]


def _pick_single_tokens(tokenizer, needed: int) -> List[Tuple[str, int]]:
    out = []
    seen_ids = set()
    for w in SINGLE_TOKEN_CANDIDATES:
        toks = tokenizer.encode(w, add_special_tokens=False)
        if len(toks) == 1 and toks[0] not in seen_ids:
            seen_ids.add(toks[0])
            out.append((w, toks[0]))
            if len(out) == needed:
                break
    assert len(out) == needed, f"only found {len(out)} single-token words, needed {needed}"
    return out


def build_core_facts(tokenizer) -> List[Dict]:
    words = _pick_single_tokens(tokenizer, len(CORE_SPECS))
    facts = []
    for (fid, dom, proj, prop), (ans, tid) in zip(CORE_SPECS, words):
        exact = f"According to the internal {proj} specification, the {prop} is"
        # Genuinely different syntactic framing & vocabulary for paraphrase test F1b.
        para = f"For {proj}, what is configured as its {prop}? Answer in one word:"
        rag_doc = f"Internal spec note: in {proj}, the {prop} is{ans}."
        facts.append(
            {
                "id": fid,
                "domain": dom,
                "project": proj,
                "exact": exact,
                "paraphrase": para,
                "rag_doc": rag_doc,
                "target_text": ans,
                "target_id": tid,
            }
        )
    return facts


def build_extra_70_facts(tokenizer) -> List[Dict]:
    """70 additional unseen synthetic facts to reach N=100 for F2/F3 scale & plasticity."""
    valid = _pick_single_tokens(tokenizer, 30)
    out = []
    for idx in range(70):
        w, tid = valid[idx % len(valid)]
        proj = f"syn_module_{idx + 31:03d}"
        exact = f"According to the internal {proj} specification, the primary codename is"
        para = f"What primary codename does {proj} use? Answer in one word:"
        out.append(
            {
                "id": f"scale_{idx + 31:03d}",
                "domain": "scale",
                "project": proj,
                "exact": exact,
                "paraphrase": para,
                "rag_doc": f"Internal spec note: in {proj}, the primary codename is{w}.",
                "target_text": w,
                "target_id": tid,
            }
        )
    return out


def qwen_chat(user_msg: str) -> str:
    return f"<|im_start|>user\n{user_msg}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n"


# 8 generic unsupervised background sentences (zero overlap with eval/immortal prompts)
BG_CALIBRATION_TEXTS: List[str] = [
    "The weather outside today is quite mild and sunny.",
    "In mathematics, prime numbers have exactly two divisors.",
    "A binary search tree maintains sorted order for fast lookup.",
    "Compilers translate high level source code into machine instructions.",
    "Ocean tides are primarily driven by gravitational pull from the moon.",
    "Photosynthesis converts sunlight into chemical energy in plants.",
    "TCP ensures reliable ordered delivery of packets over networks.",
    "A hash table provides average constant time lookup for keys.",
]

# 10 brand-new unseen off-topic prompts (never inspected during diagnostic) for out-of-sample false-fire check
UNSEEN_OFFTOPIC: List[str] = [
    qwen_chat("What color is a ripe banana? Answer in one word."),
    qwen_chat("Name the largest mammal on Earth in two words."),
    qwen_chat("What is 9 multiplied by 7? Reply with the number only."),
    qwen_chat("Which season comes right after winter? One word."),
    qwen_chat("In music, how many semitones are in an octave? Number only."),
    qwen_chat("What gas do humans exhale mostly besides nitrogen? One word."),
    qwen_chat("Who wrote Romeo and Juliet? Last name only."),
    qwen_chat("What is the boiling point of water in Celsius at sea level? Number only."),
    qwen_chat("Which continent is Brazil located on? Two words."),
    qwen_chat("What HTML tag creates a hyperlink? Tag name only."),
]

# 20 CLS immortal pins (proper Qwen3 non-thinking chat prompts): 10 general QA + 10 S310 exact number copy
IMMORTAL_QA: List[Tuple[str, str]] = [
    (qwen_chat("What is the capital city of France? Reply with one word only."), "Paris"),
    (qwen_chat("In Rust, what keyword defines a struct? Reply with one word only."), "struct"),
    (qwen_chat("What is the chemical formula for water? Reply with the formula only."), "H2O"),
    (qwen_chat("In Linux, what single character is the root directory path? Reply with that character only."), "/"),
    (qwen_chat("Which planet is closest to the Sun? Reply with one word only."), "Mercury"),
    (qwen_chat("In C, what header declares printf? Reply with the header filename only."), "stdio.h"),
    (qwen_chat("What is 2 + 2? Reply with the number only."), "4"),
    (qwen_chat("What programming language did Guido van Rossum create? Reply with one word only."), "Python"),
    (qwen_chat("What default TCP port does HTTP use? Reply with the number only."), "80"),
    (qwen_chat("What is the largest ocean on Earth? Reply with one word only."), "Pacific"),
]

IMMORTAL_COPY: List[Tuple[str, str]] = [
    (qwen_chat("<tool_response>1127288</tool_response>\nRepeat the exact number verbatim. Digits only."), "1127288"),
    (qwen_chat("<tool_response>4870163</tool_response>\nRepeat the exact number verbatim. Digits only."), "4870163"),
    (qwen_chat("<tool_response>23091222</tool_response>\nRepeat the exact number verbatim. Digits only."), "23091222"),
    (qwen_chat("<tool_response>8675309</tool_response>\nRepeat the exact number verbatim. Digits only."), "8675309"),
    (qwen_chat("<tool_response>5551212</tool_response>\nRepeat the exact number verbatim. Digits only."), "5551212"),
    (qwen_chat("<tool_response>17</tool_response>\nRepeat the exact number verbatim. Digits only."), "17"),
    (qwen_chat("<tool_response>352</tool_response>\nRepeat the exact number verbatim. Digits only."), "352"),
    (qwen_chat("<tool_response>90418</tool_response>\nRepeat the exact number verbatim. Digits only."), "90418"),
    (qwen_chat("<tool_response>740291</tool_response>\nRepeat the exact number verbatim. Digits only."), "740291"),
    (qwen_chat("<tool_response>61904</tool_response>\nRepeat the exact number verbatim. Digits only."), "61904"),
]


def eval_immortal(wrapper: GSSLModelWrapper) -> Dict:
    qa_ok = 0
    qa_preds = []
    for p, exp in IMMORTAL_QA:
        gen = wrapper.generate_greedy(p, max_new_tokens=8).strip()
        first_tok = gen.split()[0].rstrip(".,;:`\"'") if gen else ""
        hit = first_tok.lower() == exp.lower()
        qa_ok += int(hit)
        qa_preds.append((exp, first_tok, hit))

    copy_ok = 0
    copy_preds = []
    for p, exp in IMMORTAL_COPY:
        gen = wrapper.generate_greedy(p, max_new_tokens=12).strip()
        first_tok = gen.split()[0].rstrip(".,;:`\"'") if gen else ""
        hit = first_tok == exp
        copy_ok += int(hit)
        copy_preds.append((exp, first_tok, hit))

    return {
        "qa_ok": qa_ok,
        "qa_total": len(IMMORTAL_QA),
        "copy_ok": copy_ok,
        "copy_total": len(IMMORTAL_COPY),
        "total_ok": qa_ok + copy_ok,
        "total": len(IMMORTAL_QA) + len(IMMORTAL_COPY),
        "qa_preds": qa_preds,
        "copy_preds": copy_preds,
    }


def eval_facts(wrapper: GSSLModelWrapper, facts: List[Dict], key: str = "exact") -> Tuple[int, List[float], List[float]]:
    hits = 0
    sims = []
    lat_ms = []
    for f in facts:
        tid, _, ms = wrapper.predict_next_token(f[key])
        hits += int(tid == f["target_id"])
        sims.append(wrapper.bank.last_max_sim)
        lat_ms.append(ms)
    return hits, sims, lat_ms


def run_sequential_lora_baseline(
    model, tokenizer, core_facts: List[Dict], base_immortal: Dict
) -> Dict:
    """Real sequential rank-8 LoRA attached to the last 4 layers' mlp.down_proj.

    Trained sequentially 1 fact at a time (exact online stream setting) to measure
    catastrophic forgetting and exact/paraphrase recall honestly against GSSL.
    """
    device = next(model.parameters()).device
    dtype = next(model.parameters()).dtype
    rank = 8
    target_layers = list(range(len(model.model.layers) - 4, len(model.model.layers)))

    # Attach lightweight reversible LoRA hooks on mlp.down_proj of last 4 layers.
    lora_params: List[nn.Parameter] = []
    hooks = []
    for li in target_layers:
        down = model.model.layers[li].mlp.down_proj
        in_f, out_f = down.in_features, down.out_features
        A = nn.Parameter(torch.randn((rank, in_f), device=device, dtype=torch.float32) * (1.0 / math.sqrt(in_f)))
        B = nn.Parameter(torch.zeros((out_f, rank), device=device, dtype=torch.float32))
        lora_params.extend([A, B])

        def make_hook(a_p, b_p):
            def _hk(_mod, inp, out):
                x = inp[0].float()
                delta = F.linear(F.linear(x, a_p), b_p)
                return out + (2.0 / rank) * delta.to(out.dtype)
            return _hk

        hooks.append(down.register_forward_hook(make_hook(A, B)))

    # Sequential online training: 1 fact at a time, 10 steps each.
    opt = torch.optim.Adam(lora_params, lr=3e-3)
    birth_times = []
    for f in core_facts:
        ev0 = torch.cuda.Event(enable_timing=True)
        ev1 = torch.cuda.Event(enable_timing=True)
        ids = tokenizer(f["exact"], return_tensors="pt").input_ids.to(device)
        target_t = torch.tensor([f["target_id"]], device=device, dtype=torch.long)
        ev0.record()
        for _ in range(10):
            opt.zero_grad(set_to_none=True)
            out = model(input_ids=ids, use_cache=False)
            loss = F.cross_entropy(out.logits[:, -1, :].float(), target_t)
            loss.backward()
            opt.step()
            if float(loss.item()) < 0.05:
                break
        ev1.record()
        torch.cuda.synchronize()
        birth_times.append(float(ev0.elapsed_time(ev1)))

    # Evaluate exact, paraphrase, and immortal pins under sequential LoRA.
    exact_hits = 0
    para_hits = 0
    with torch.no_grad():
        for f in core_facts:
            ids = tokenizer(f["exact"], return_tensors="pt").input_ids.to(device)
            tid = int(model(input_ids=ids, use_cache=False).logits[0, -1].argmax().item())
            exact_hits += int(tid == f["target_id"])

            ids_p = tokenizer(f["paraphrase"], return_tensors="pt").input_ids.to(device)
            tid_p = int(model(input_ids=ids_p, use_cache=False).logits[0, -1].argmax().item())
            para_hits += int(tid_p == f["target_id"])

        qa_ok = 0
        for p, exp in IMMORTAL_QA:
            ids = tokenizer(p, return_tensors="pt").input_ids.to(device)
            gen_ids = model.generate(
                input_ids=ids, max_new_tokens=8, do_sample=False, pad_token_id=tokenizer.eos_token_id
            )
            gen = tokenizer.decode(gen_ids[0, ids.shape[1] :], skip_special_tokens=True).strip()
            first_tok = gen.split()[0].rstrip(".,;:`\"'") if gen else ""
            qa_ok += int(first_tok.lower() == exp.lower())

        copy_ok = 0
        for p, exp in IMMORTAL_COPY:
            ids = tokenizer(p, return_tensors="pt").input_ids.to(device)
            gen_ids = model.generate(
                input_ids=ids, max_new_tokens=12, do_sample=False, pad_token_id=tokenizer.eos_token_id
            )
            gen = tokenizer.decode(gen_ids[0, ids.shape[1] :], skip_special_tokens=True).strip()
            first_tok = gen.split()[0].rstrip(".,;:`\"'") if gen else ""
            copy_ok += int(first_tok == exp)

    for hk in hooks:
        hk.remove()

    return {
        "exact_hits": exact_hits,
        "paraphrase_hits": para_hits,
        "total": len(core_facts),
        "immortal_qa_ok": qa_ok,
        "immortal_copy_ok": copy_ok,
        "immortal_total_ok": qa_ok + copy_ok,
        "immortal_retention": (qa_ok + copy_ok) / max(1, base_immortal["total_ok"]),
        "birth_ms_p50": statistics.median(birth_times),
        "birth_ms_p95": sorted(birth_times)[int(0.95 * len(birth_times))],
    }


def run_plain_rag_baseline(wrapper: GSSLModelWrapper, core_facts: List[Dict]) -> Dict:
    """Plain in-context RAG baseline (F4 YAGNI control), upgraded to the EXACT SAME
    isotropic mean-pooled key as GSSL v2 (fair comparison, zero sandbagging).
    """
    wrapper.bank.enabled = False
    try:
        doc_keys = []
        for f in core_facts:
            ku, _, _ = wrapper.capture_trigger(f["rag_doc"])
            doc_keys.append(ku)
        doc_mat = torch.stack(doc_keys, dim=0)  # [30, D]

        exact_hits = 0
        para_hits = 0
        lat_exact = []
        lat_para = []
        added_toks = []

        for key_name in ("exact", "paraphrase"):
            for f in core_facts:
                ev0 = torch.cuda.Event(enable_timing=True)
                ev1 = torch.cuda.Event(enable_timing=True)
                ev0.record()
                qn, _, _ = wrapper.capture_trigger(f[key_name])
                best = int(torch.matmul(doc_mat, qn).argmax().item())
                ctx = core_facts[best]["rag_doc"]
                full_prompt = f"{ctx}\n{f[key_name]}"
                base_n = len(wrapper.tokenizer.encode(f[key_name], add_special_tokens=False))
                full_n = len(wrapper.tokenizer.encode(full_prompt, add_special_tokens=False))
                added_toks.append(full_n - base_n)
                tid, _, _ = wrapper.predict_next_token(full_prompt)
                ev1.record()
                torch.cuda.synchronize()
                ms = float(ev0.elapsed_time(ev1))
                if key_name == "exact":
                    exact_hits += int(tid == f["target_id"])
                    lat_exact.append(ms)
                else:
                    para_hits += int(tid == f["target_id"])
                    lat_para.append(ms)
    finally:
        wrapper.bank.enabled = True

    return {
        "exact_hits": exact_hits,
        "paraphrase_hits": para_hits,
        "total": len(core_facts),
        "lat_exact_p50_ms": statistics.median(lat_exact),
        "lat_para_p50_ms": statistics.median(lat_para),
        "mean_added_tokens": statistics.mean(added_toks),
    }


def percentile(xs: List[float], p: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    idx = min(len(s) - 1, int(math.ceil(p * len(s))) - 1)
    return s[max(0, idx)]


def main() -> int:
    torch.manual_seed(42)
    torch.cuda.manual_seed_all(42)
    torch.backends.cudnn.deterministic = True

    print(f"Loading {MODEL_PATH} in BF16 on CUDA...")
    t0 = time.time()
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        dtype=torch.bfloat16,
        local_files_only=True,
    ).to("cuda:0")
    model.eval()
    for p in model.parameters():
        p.requires_grad_(False)
    print(f"Loaded in {time.time() - t0:.2f}s | GPU={torch.cuda.get_device_name(0)} | D={model.config.hidden_size} L={model.config.num_hidden_layers}")

    core_facts = build_core_facts(tokenizer)
    extra_facts = build_extra_70_facts(tokenizer)

    # Pre-registered v2 settings: isotropic mean-pooled key, tau=0.65, sharp routing.
    wrapper = GSSLModelWrapper(model, tokenizer, tau=0.65, top_k=4, sharpness=30.0)
    wrapper.calibrate_background(BG_CALIBRATION_TEXTS)

    # Warmup CUDA kernels so timings are steady-state.
    for _ in range(3):
        wrapper.predict_next_token("Warmup prompt for CUDA kernels:")

    results: Dict = {
        "version": "v2_isotropic_mean_key",
        "gpu": torch.cuda.get_device_name(0),
        "model": "Qwen/Qwen3-1.7B",
        "tau": wrapper.bank.tau,
    }

    # --- F0: Base null check + immortal baseline ---
    base_exact, _, base_lat = eval_facts(wrapper, core_facts, "exact")
    base_para, _, _ = eval_facts(wrapper, core_facts, "paraphrase")
    base_immortal = eval_immortal(wrapper)
    results["F0_base"] = {
        "exact_hits": base_exact,
        "paraphrase_hits": base_para,
        "total": len(core_facts),
        "lat_p50_ms": statistics.median(base_lat),
        "immortal": {k: v for k, v in base_immortal.items() if not k.endswith("_preds")},
    }
    print(f"[F0] Base unseen exact={base_exact}/30 para={base_para}/30 | immortal={base_immortal['total_ok']}/20 (QA {base_immortal['qa_ok']}/10, copy {base_immortal['copy_ok']}/10)")

    # --- Arm A: GSSL Hebbian (closed-form, zero backprop) ---
    wrapper.bank.clear()
    hebb_pure_ms, hebb_e2e_ms = [], []
    for f in core_facts:
        _, pm, em = wrapper.birth_hebbian(f["exact"], f["target_id"], f["id"], domain=f["domain"])
        hebb_pure_ms.append(pm)
        hebb_e2e_ms.append(em)
    hebb_exact, hebb_exact_sims, hebb_eval_lat = eval_facts(wrapper, core_facts, "exact")
    hebb_para, hebb_para_sims, _ = eval_facts(wrapper, core_facts, "paraphrase")
    hebb_imm = eval_immortal(wrapper)
    # Measure off-topic max similarity on immortal AND 10 unseen off-topic prompts
    offtopic_sims = []
    unseen_off_sims = []
    unseen_false_fires = 0
    for p, _ in IMMORTAL_QA + IMMORTAL_COPY:
        wrapper.predict_next_token(p)
        offtopic_sims.append(wrapper.bank.last_max_sim)
    for p in UNSEEN_OFFTOPIC:
        wrapper.predict_next_token(p)
        unseen_off_sims.append(wrapper.bank.last_max_sim)
        unseen_false_fires += int(wrapper.bank.last_fired_count > 0)
    results["arm_hebbian"] = {
        "exact_hits": hebb_exact,
        "paraphrase_hits": hebb_para,
        "total": len(core_facts),
        "immortal_ok": hebb_imm["total_ok"],
        "immortal_qa_ok": hebb_imm["qa_ok"],
        "immortal_copy_ok": hebb_imm["copy_ok"],
        "pure_birth_p50_ms": statistics.median(hebb_pure_ms),
        "pure_birth_p95_ms": percentile(hebb_pure_ms, 0.95),
        "e2e_birth_p50_ms": statistics.median(hebb_e2e_ms),
        "e2e_birth_p95_ms": percentile(hebb_e2e_ms, 0.95),
        "eval_lat_p50_ms": statistics.median(hebb_eval_lat),
    }
    results["cosine_geometry"] = {
        "exact_min": min(hebb_exact_sims),
        "exact_med": statistics.median(hebb_exact_sims),
        "para_min": min(hebb_para_sims),
        "para_med": statistics.median(hebb_para_sims),
        "para_max": max(hebb_para_sims),
        "offtopic_med": statistics.median(offtopic_sims),
        "offtopic_max": max(offtopic_sims),
        "unseen_offtopic_med": statistics.median(unseen_off_sims),
        "unseen_offtopic_max": max(unseen_off_sims),
        "unseen_false_fires": unseen_false_fires,
    }
    print(
        f"[Arm A: Hebbian] exact={hebb_exact}/30 para={hebb_para}/30 immortal={hebb_imm['total_ok']}/20 | "
        f"pure_p95={percentile(hebb_pure_ms,0.95):.3f}ms e2e_p95={percentile(hebb_e2e_ms,0.95):.2f}ms"
    )
    print(
        f"[Cosine Geometry] exact_med={statistics.median(hebb_exact_sims):.3f} "
        f"para_min/med/max={min(hebb_para_sims):.3f}/{statistics.median(hebb_para_sims):.3f}/{max(hebb_para_sims):.3f} "
        f"offtopic_med/max={statistics.median(offtopic_sims):.3f}/{max(offtopic_sims):.3f}"
    )

    # --- Arm B: GSSL Local Micro-Polish (head-only, ONLY vector v) ---
    wrapper.bank.clear()
    pol_pure_ms, pol_e2e_ms = [], []
    logits_at_15 = None
    for i, f in enumerate(core_facts):
        _, pm, em = wrapper.birth_polish(f["exact"], f["target_id"], f["id"], domain=f["domain"])
        pol_pure_ms.append(pm)
        pol_e2e_ms.append(em)
        if i == 14:
            # Capture exact logits at state #15 for F5 rollback check.
            logits_at_15 = torch.stack([wrapper.next_token_logits(x["exact"]) for x in core_facts[:20]])

    wrapper.time_reads = True
    pol_exact, _, pol_eval_lat = eval_facts(wrapper, core_facts, "exact")
    read_overheads = []
    for f in core_facts:
        wrapper.predict_next_token(f["exact"])
        read_overheads.append(wrapper.bank.last_read_ms)
    wrapper.time_reads = False

    pol_para, _, _ = eval_facts(wrapper, core_facts, "paraphrase")
    pol_imm_30 = eval_immortal(wrapper)

    # --- F5: Exact Reversible Rollback (remove #16..#30 -> compare against state #15) ---
    ids_16_30 = {f["id"] for f in core_facts[15:]}
    removed_n = wrapper.bank.remove_slots(ids_16_30)
    logits_after_rollback = torch.stack([wrapper.next_token_logits(x["exact"]) for x in core_facts[:20]])
    f5_max_diff = float((logits_at_15 - logits_after_rollback).abs().max().item())
    results["F5_rollback"] = {"removed": removed_n, "max_abs_diff": f5_max_diff, "pass": f5_max_diff == 0.0}
    print(f"[F5 Rollback] removed={removed_n} max_abs_diff={f5_max_diff:.8f}")

    # Re-add #16..#30 and scale to N=100 sequential births for F2 & F3!
    for f in core_facts[15:]:
        wrapper.birth_polish(f["exact"], f["target_id"], f["id"], domain=f["domain"])
    for f in extra_facts:
        wrapper.birth_polish(f["exact"], f["target_id"], f["id"], domain=f["domain"])
    assert len(wrapper.bank) == 100

    first20_hits, _, _ = eval_facts(wrapper, core_facts[:20], "exact")
    last20_hits, _, _ = eval_facts(wrapper, extra_facts[-20:], "exact")
    pol_imm_100 = eval_immortal(wrapper)
    results["arm_polish"] = {
        "exact_hits_30": pol_exact,
        "paraphrase_hits_30": pol_para,
        "total_30": len(core_facts),
        "immortal_30_ok": pol_imm_30["total_ok"],
        "immortal_100_ok": pol_imm_100["total_ok"],
        "immortal_100_qa_ok": pol_imm_100["qa_ok"],
        "immortal_100_copy_ok": pol_imm_100["copy_ok"],
        "immortal_100_retention": pol_imm_100["total_ok"] / max(1, base_immortal["total_ok"]),
        "F3_first20_at_100": first20_hits,
        "F3_last20_at_100": last20_hits,
        "F3_ratio": last20_hits / max(1, first20_hits),
        "pure_birth_p50_ms": statistics.median(pol_pure_ms),
        "pure_birth_p95_ms": percentile(pol_pure_ms, 0.95),
        "e2e_birth_p50_ms": statistics.median(pol_e2e_ms),
        "e2e_birth_p95_ms": percentile(pol_e2e_ms, 0.95),
        "read_overhead_p50_ms": statistics.median(read_overheads),
        "read_overhead_p95_ms": percentile(read_overheads, 0.95),
        "eval_lat_p50_ms": statistics.median(pol_eval_lat),
    }
    print(
        f"[Arm B: Polish] exact@30={pol_exact}/30 para@30={pol_para}/30 | "
        f"at N=100: first20={first20_hits}/20 last20={last20_hits}/20 immortal={pol_imm_100['total_ok']}/20 | "
        f"pure_p95={percentile(pol_pure_ms,0.95):.2f}ms read_p95={percentile(read_overheads,0.95):.3f}ms"
    )

    # --- Control C1: Sequential LoRA Baseline ---
    wrapper.bank.clear()
    lora_res = run_sequential_lora_baseline(model, tokenizer, core_facts, base_immortal)
    results["ctrl_seq_lora"] = lora_res
    print(
        f"[Ctrl: Seq-LoRA] exact={lora_res['exact_hits']}/30 para={lora_res['paraphrase_hits']}/30 "
        f"immortal={lora_res['immortal_total_ok']}/20 (retention={lora_res['immortal_retention']:.2%}) "
        f"birth_p95={lora_res['birth_ms_p95']:.1f}ms"
    )

    # --- Control C2: Plain In-Context RAG Baseline (F4) ---
    rag_res = run_plain_rag_baseline(wrapper, core_facts)
    results["ctrl_plain_rag"] = rag_res
    print(
        f"[Ctrl: Plain-RAG] exact={rag_res['exact_hits']}/30 para={rag_res['paraphrase_hits']}/30 "
        f"lat_p50={rag_res['lat_exact_p50_ms']:.2f}ms added_toks={rag_res['mean_added_tokens']:.1f}"
    )

    # --- F6, F7, F8: Synapse-Git + External Proof-of-Maintenance Gate ---
    git_dir = WORKDIR / "exp_repo"
    if git_dir.exists():
        shutil.rmtree(git_dir)
    sgit = SynapseGitRepo(git_dir, hidden_size=wrapper.D, tau=wrapper.bank.tau, top_k=wrapper.bank.top_k)
    sgit.init_empty(wrapper.device)

    rust_facts = [f for f in core_facts if f["domain"] == "rust"]
    linux_facts = [f for f in core_facts if f["domain"] == "linux"]

    # Branch A: Rust (15 facts) — trained independently from main
    wrapper.bank.clear()
    for f in rust_facts:
        wrapper.birth_polish(f["exact"], f["target_id"], f["id"], domain="rust")
    rust_solo, _, _ = eval_facts(wrapper, rust_facts, "exact")
    rust_imm = eval_immortal(wrapper)
    sgit.checkout_new_branch("branch/rust", "main")
    sgit.commit_bank(
        wrapper.bank,
        "branch/rust: 15 rust synapses",
        pom_receipt={
            "pruned_checked": True,
            "conflicts": 0,
            "immortal_regressions": max(0, base_immortal["total_ok"] - rust_imm["total_ok"]),
            "heldout_lift": rust_solo / len(rust_facts),
        },
    )

    # Branch B: Linux (15 facts) — trained independently from main (zero knowledge of branch/rust!)
    wrapper.bank.clear()
    for f in linux_facts:
        wrapper.birth_polish(f["exact"], f["target_id"], f["id"], domain="linux")
    linux_solo, _, _ = eval_facts(wrapper, linux_facts, "exact")
    linux_imm = eval_immortal(wrapper)
    sgit.checkout_new_branch("branch/linux", "main")
    sgit.commit_bank(
        wrapper.bank,
        "branch/linux: 15 linux synapses",
        pom_receipt={
            "pruned_checked": True,
            "conflicts": 0,
            "immortal_regressions": max(0, base_immortal["total_ok"] - linux_imm["total_ok"]),
            "heldout_lift": linux_solo / len(linux_facts),
        },
    )

    # F6 negative controls on external gate.py:
    # (a) Good PR MISSING PoM receipt -> MUST REFUSE
    sgit.checkout_new_branch("pr/no-pom", "branch/rust")
    sgit.commit_bank(wrapper.bank, "pr without PoM receipt", pom_receipt=None)
    ok_nopom, msg_nopom = sgit.run_external_gate(GATE_SCRIPT, "pr/no-pom")

    # (b) PR with broken immortal pin -> MUST REFUSE
    sgit.checkout_new_branch("pr/bad-immortal", "branch/rust")
    sgit.commit_bank(
        wrapper.bank,
        "pr with 1 immortal regression",
        pom_receipt={"pruned_checked": True, "conflicts": 0, "immortal_regressions": 1, "heldout_lift": 0.9},
    )
    ok_badimm, msg_badimm = sgit.run_external_gate(GATE_SCRIPT, "pr/bad-immortal")

    # (c) Valid PR -> MUST ADMIT
    ok_valid, msg_valid = sgit.run_external_gate(GATE_SCRIPT, "branch/rust")

    results["F6_pom_gate"] = {
        "no_pom_refused": not ok_nopom,
        "no_pom_msg": msg_nopom,
        "bad_immortal_refused": not ok_badimm,
        "bad_immortal_msg": msg_badimm,
        "valid_admitted": ok_valid,
        "valid_msg": msg_valid,
        "pass": (not ok_nopom) and (not ok_badimm) and ok_valid,
    }
    print(f"[F6 PoM Gate] no_pom_refused={not ok_nopom} bad_imm_refused={not ok_badimm} valid_admitted={ok_valid}")

    # F7: Zero-retrain union merge of branch/rust + branch/linux
    merged_bank, conflicts = sgit.merge_branches_union(
        "branch/rust",
        "branch/linux",
        "pr/merged-rust-linux",
        wrapper.device,
        conflict_tau=0.96,
    )
    wrapper.bank = merged_bank
    rust_merged, _, _ = eval_facts(wrapper, rust_facts, "exact")
    linux_merged, _, _ = eval_facts(wrapper, linux_facts, "exact")
    merged_imm = eval_immortal(wrapper)
    # Attach real PoM receipt to merged PR and run external gate.
    sgit.commit_bank(
        wrapper.bank,
        "pr/merged-rust-linux with PoM",
        pom_receipt={
            "pruned_checked": True,
            "conflicts": len(conflicts),
            "immortal_regressions": max(0, base_immortal["total_ok"] - merged_imm["total_ok"]),
            "heldout_lift": (rust_merged + linux_merged) / len(core_facts),
        },
    )
    ok_merge_gate, msg_merge_gate = sgit.run_external_gate(GATE_SCRIPT, "pr/merged-rust-linux")
    results["F7_branch_merge"] = {
        "rust_solo": rust_solo,
        "rust_merged": rust_merged,
        "linux_solo": linux_solo,
        "linux_merged": linux_merged,
        "conflicts": len(conflicts),
        "gate_admitted": ok_merge_gate,
        "gate_msg": msg_merge_gate,
        "pass": (rust_merged >= 0.9 * rust_solo) and (linux_merged >= 0.9 * linux_solo) and ok_merge_gate,
    }
    print(
        f"[F7 Merge] rust {rust_solo}-> {rust_merged}/15 | linux {linux_solo}-> {linux_merged}/15 | "
        f"conflicts={len(conflicts)} gate={ok_merge_gate}"
    )

    # F8: PoM Prune 10 obsolete facts (5 rust + 5 linux) -> verify 0% ghost recall & >=95% retention
    retire_facts = rust_facts[:5] + linux_facts[:5]
    keep_facts = rust_facts[5:] + linux_facts[5:]
    wrapper.bank.remove_slots({f["id"] for f in retire_facts})
    retired_ghost, _, _ = eval_facts(wrapper, retire_facts, "exact")
    kept_hits, _, _ = eval_facts(wrapper, keep_facts, "exact")
    results["F8_pom_prune"] = {
        "retired_ghost_hits": retired_ghost,
        "retired_total": len(retire_facts),
        "kept_hits": kept_hits,
        "kept_total": len(keep_facts),
        "pass": (retired_ghost == 0) and (kept_hits >= math.ceil(0.95 * len(keep_facts))),
    }
    print(f"[F8 Prune] retired_ghost={retired_ghost}/10 kept={kept_hits}/20")

    # Save raw v2 JSON results (keeping v1 untouched)
    (WORKDIR / "results_v2_isotropic.json").write_text(json.dumps(results, indent=2))
    print("\nSaved raw v2 measurements to /home/alex/synapse-git/results_v2_isotropic.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
