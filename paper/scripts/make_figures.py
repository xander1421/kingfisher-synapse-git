#!/usr/bin/env python3
"""Generate publication-grade vector PDF figures strictly from committed JSON receipts.
ZERO hardcoded result numbers — every plotted value and annotation is read from repo JSON files.
"""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT / "paper" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman", "serif"],
    "mathtext.fontset": "stix",
    "font.size": 9.5,
    "axes.titlesize": 10.2,
    "axes.labelsize": 9.3,
    "xtick.labelsize": 8.4,
    "ytick.labelsize": 8.4,
    "legend.fontsize": 7.6,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

C_PINE = "#0b6e55"
C_BLUE = "#1952c4"
C_RED = "#b42318"
C_AMBER = "#b54708"
C_LIGHT = "#e2f4ee"
C_BLUE_BG = "#e7effd"
C_DARK = "#10201c"


def make_fig1_architecture() -> None:
    fleet = json.loads((ROOT / "paper" / "data" / "fleet_4brick_verified.json").read_text())
    opcodes = json.loads((ROOT / "paper" / "data" / "opcode_audit_verified.json").read_text())
    all51 = json.loads((ROOT / "paper" / "data" / "kflo2_all51_4way_verified.json").read_text())
    v21 = json.loads((ROOT / "results_rsi_v21_confirmatory_federated.json").read_text())

    med_ms = fleet["sign_toggle_linux_cuda"]["internal_median_ms"]
    http_ms = fleet["sign_toggle_linux_cuda"]["http_median_ms"]
    imm_ok = v21["pooled_3seed"]["abstain"]["imm_abstain"]
    imm_tot = v21["pooled_3seed"]["abstain"]["imm_60"]
    off_ok = v21["pooled_3seed"]["abstain"]["off_abstain"]
    off_tot = v21["pooled_3seed"]["abstain"]["off_30"]
    abstain_pct = int(round(100.0 * (imm_ok + off_ok) / (imm_tot + off_tot)))

    total_fp = sum(
        v["fp_arith_ops"]
        for k, v in opcodes.items()
        if isinstance(v, dict) and "fp_arith_ops" in v
    )
    n_kernels = opcodes["kflo2_cuda_sm89_sass"]["num_kernels"]
    cuda_arch = opcodes["kflo2_cuda_sm89_sass"]["expected_arch"]
    m_pass = all51["fourway_memcmp_pass"]
    m_tot = all51["total_4way_mode_checks"]
    t_pass = all51["fourway_tamper_pass"]
    n_proj = all51["n_projections"]

    fig, ax = plt.subplots(figsize=(10.4, 3.75))
    ax.set_xlim(0, 104)
    ax.set_ylim(0, 44.5)
    ax.axis("off")

    def box(x, y, w, h, title, lines, fc="#f8f9f6", ec="#98a2b3", title_c="#111b18", text_c="#344054", lw=1.2):
        r = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.5,rounding_size=1.1",
                                   facecolor=fc, edgecolor=ec, linewidth=lw)
        ax.add_patch(r)
        ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top",
                fontsize=9.3, fontweight="bold", color=title_c)
        for idx, (ln, is_mono) in enumerate(lines):
            ax.text(x + w / 2, y + h - 6.2 - idx * 3.35, ln, ha="center", va="top",
                    fontsize=7.7, color=text_c, family="monospace" if is_mono else "serif")

    def arrow(x1, y1, x2, y2, col="#10201c"):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>,head_width=0.26,head_length=0.38", color=col, lw=1.4))

    box(1.2, 23.8, 22.0, 18.2, "Project Manifest",
        [("kf.toml + 5-tool kf-mcp", True),
         ("SHA-256 pinned bricks", False),
         (r"$s_m \in \{-1,\, 0,\, +1\}$", False)],
        fc="#f8f9f6", ec="#98a2b3")

    box(27.2, 23.8, 23.0, 18.2, "Frozen BF16 Anchor",
        [("Qwen/Qwen3-4B (36L)", True),
         ("L0..L18 frozen; tail_strip=12", True),
         ("CUDA / Metal MPS", False)],
        fc="#ffffff", ec=C_PINE, lw=1.5)

    box(54.2, 23.8, 22.6, 18.2, "L18 Null-Sphere Gate",
        [(r"$z = (\hat{u}-\mu_{\mathrm{bg}})/\|\hat{u}-\mu_{\mathrm{bg}}\|_2$", False),
         (r"Voronoi $\tilde{\tau}_{m,k}$ guard", False),
         (f"{abstain_pct}% fixed-probe abstain", False)],
        fc=C_LIGHT, ec=C_PINE, lw=1.3)

    box(80.8, 23.8, 22.0, 18.2, "Swappable .kfbrick",
        [("L19..L35 MLP LoRA (r=16)", True),
         ("A(CUDA) + B/C/D(MPS)", True),
         (f"{med_ms:.2f}ms sync / {http_ms:.2f}ms HTTP", False)],
        fc=C_DARK, ec="#27443d", title_c="#eef3f0", text_c="#a7f3d0", lw=1.4)

    arrow(23.8, 32.9, 26.6, 32.9)
    arrow(50.8, 32.9, 53.6, 32.9, C_PINE)
    arrow(77.4, 32.9, 80.2, 32.9, C_PINE)

    box(1.2, 2.0, 101.6, 13.8,
        f"S283 KFLO v2 Zero-Float Cross-ISA Verification Engine ({total_fp} FP Arithmetic Opcodes)",
        [("isqrt_u128  |  shift-subtract udiv_u128_u64  |  clz64 qx  |  192-bit mul_rshift_odd_i128  |  FIPS 180-4 SHA-256", True),
         (f"Rust std == x86-64 C == CUDA {cuda_arch} ({n_kernels} kernels) == Apple ARM64  [{m_pass}/{m_tot} memcmp==0; {t_pass}/{n_proj} 4-way tamper]", True)],
        fc=C_BLUE_BG, ec=C_BLUE, title_c="#111b18", text_c="#1e3a8a", lw=1.4)

    arrow(65.5, 23.1, 65.5, 16.5, C_BLUE)
    arrow(91.8, 23.1, 91.8, 16.5, C_BLUE)
    ax.text(78.6, 19.8, "pack .kflo2 + Q24 i64 inputs", ha="center", va="center",
            fontsize=8.0, color=C_BLUE, fontweight="bold")

    fig.tight_layout(pad=0.25)
    fig.savefig(FIG_DIR / "fig_architecture.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / "fig_architecture.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def make_fig2_kflo2_precision() -> None:
    d = json.loads((ROOT / "paper" / "data" / "kflo2_all51_4way_verified.json").read_text())
    assert d["fire_a"] and d["fire_b"], "Expected non-vacuous dual firing in kflo2_all51_4way_verified.json"
    rows = d["projections"]
    layers = sorted({r["layer"] for r in rows})
    under_1e5 = d["under_1e5_count"]
    n_proj = d["n_projections"]

    by_proj = {p: [] for p in ("gate_proj", "up_proj", "down_proj")}
    leg_down, dyn_down, peak_down = [], [], []
    for li in layers:
        for p in ("gate_proj", "up_proj", "down_proj"):
            r = next(x for x in rows if x["layer"] == li and x["proj"] == p)
            by_proj[p].append(r["err_dynamic_qx_fp64"])
            if p == "down_proj":
                leg_down.append(r["err_legacy_q24_fp64"])
                dyn_down.append(r["err_dynamic_qx_fp64"])
                peak_down.append(max(abs(r["x_min"]), abs(r["x_max"])))

    l35_leg = leg_down[-1]
    l35_dyn = dyn_down[-1]
    l35_pk = peak_down[-1]
    l35_qx = d["l35_down"]["qx"]
    ratio_k = int(round(l35_leg / l35_dyn / 1000.0))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.2, 3.2), gridspec_kw={"width_ratios": [1.38, 1.0]})

    ax1.semilogy(layers, leg_down, marker="s", ms=4.2, lw=1.4, ls="--", color=C_RED,
                 label="Legacy fixed-Q24 int32 (down_proj)")
    ax1.semilogy(layers, dyn_down, marker="o", ms=4.2, lw=1.6, color=C_PINE,
                 label="Dynamic clz64 qx (down_proj)")
    ax1.semilogy(layers, by_proj["gate_proj"], marker="^", ms=3.3, lw=1.1, alpha=0.85, color=C_BLUE,
                 label="Dynamic clz64 qx (gate_proj)")
    ax1.semilogy(layers, by_proj["up_proj"], marker="v", ms=3.3, lw=1.1, alpha=0.75, color=C_AMBER,
                 label="Dynamic clz64 qx (up_proj)")

    ax1.axhline(1e-4, color="#667085", ls=":", lw=1.1, label="Pre-reg C5 ceiling (1e-4)")
    ax1.axhline(1e-5, color=C_PINE, ls="-.", lw=0.9, alpha=0.7,
                label=f"1e-5 target ({under_1e5}/{n_proj} pass)")
    ax1.annotate(f"L35_down clip:\n{l35_leg:.4f} (FAIL)", xy=(35, l35_leg), xytext=(28.5, 0.025),
                 fontsize=7.6, color=C_RED, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.0))
    ax1.annotate(f"clz64 qx={l35_qx}:\n{l35_dyn:.2e} ({ratio_k:,}kx)", xy=(35, l35_dyn), xytext=(23.2, 1.5e-5),
                 fontsize=7.6, color=C_PINE, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_PINE, lw=1.0))

    ax1.set_title("(a) Dual-Firing Max Error vs FP64 (All 51 Projs)")
    ax1.set_xlabel("Decoder Layer (L19–L35)")
    ax1.set_ylabel("Max |y_int - y_FP64| (log scale)")
    ax1.set_xticks(layers[::2])
    ax1.set_ylim(2e-8, 4.0)
    ax1.grid(axis="y", alpha=0.25, lw=0.6)
    ax1.legend(loc="upper left", bbox_to_anchor=(0.0, 0.99), fontsize=6.9,
               frameon=True, framealpha=0.95, edgecolor="#d0d5dd")

    colors_bar = [C_RED if pk >= 128.0 else C_BLUE for pk in peak_down]
    ax2.bar(layers, peak_down, color=colors_bar, width=0.68, alpha=0.88)
    ax2.axhline(128.0, color=C_RED, ls="--", lw=1.1, label="int32 Q24 limit (128)")
    ax2.annotate(f"{l35_pk:.1f}\n(qx={l35_qx})", xy=(35, l35_pk), xytext=(28.2, 200),
                 fontsize=7.8, color=C_RED, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.0))
    ax2.set_title("(b) Real Peak |x| Input (down_proj)")
    ax2.set_xlabel("Decoder Layer (L19–L35)")
    ax2.set_ylabel("Max |x_i| (Qwen3-4B BF16)")
    ax2.set_xticks(layers[::2])
    ax2.set_ylim(0, 310)
    ax2.grid(axis="y", alpha=0.25, lw=0.6)
    ax2.legend(loc="upper left", fontsize=7.4, frameon=True, framealpha=0.95, edgecolor="#d0d5dd")

    fig.tight_layout(pad=0.7)
    fig.savefig(FIG_DIR / "fig_kflo2_precision.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / "fig_kflo2_precision.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def make_fig3_federation_negmem() -> None:
    v21 = json.loads((ROOT / "results_rsi_v21_confirmatory_federated.json").read_text())
    p = v21["pooled_3seed"]
    fleet = json.loads((ROOT / "paper" / "data" / "fleet_4brick_verified.json").read_text())

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.2, 3.35), gridspec_kw={"width_ratios": [1.14, 1.32]})

    modes = ["Gen 0\n(Base)", "A Only\n(+1, 0)", "B Only\n(0, +1)", "FED\n(+1, +1)", "Dormant\n(0, 0)", "Neg B\n(+1, -1)", "Neg A\n(-1, +1)"]
    dom_a = [
        p["domain_A_48"]["gen0"],
        p["domain_A_48"]["A_only"],
        p["domain_A_48"]["B_only"],
        p["domain_A_48"]["FED_A_plus_B"],
        sum(v21["per_seed"][s]["DORMANT_0_0"]["test_A_16"] for s in v21["per_seed"]),
        p["domain_A_48"]["NEGMEM_A_negB"],
        p["domain_A_48"]["NEGMEM_negA_B"],
    ]
    dom_b = [
        p["domain_B_48"]["gen0"],
        p["domain_B_48"]["A_only"],
        p["domain_B_48"]["B_only"],
        p["domain_B_48"]["FED_A_plus_B"],
        sum(v21["per_seed"][s]["DORMANT_0_0"]["test_B_16"] for s in v21["per_seed"]),
        p["domain_B_48"]["NEGMEM_A_negB"],
        p["domain_B_48"]["NEGMEM_negA_B"],
    ]
    x = np.arange(len(modes))
    w = 0.36
    b1 = ax1.bar(x - w / 2, dom_a, w, label="Domain A (Brick A: CUDA, /48)", color=C_BLUE)
    b2 = ax1.bar(x + w / 2, dom_b, w, label="Domain B (Brick B: MPS, /48)", color=C_PINE)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 0.7, f"{int(h)}",
                     ha="center", va="bottom", fontsize=7.2)

    ax1.axvspan(4.5, 6.5, color="#fef3f2", alpha=0.75, zorder=0)
    ax1.text(5.5, 39.2, "Double\nDissociation", ha="center", va="top", fontsize=7.4, color=C_RED, fontweight="bold")
    ax1.set_title("(a) V21 3-Seed Federation & Negative Memory")
    ax1.set_xticks(x)
    ax1.set_xticklabels(modes, fontsize=7.1)
    ax1.set_ylabel("Pooled Held-Out Passes (/48)")
    ax1.set_ylim(0, 48.5)
    ax1.grid(axis="y", alpha=0.25, lw=0.6)
    ax1.legend(loc="upper center", ncol=1, fontsize=7.0, frameon=True, framealpha=0.95, edgecolor="#d0d5dd")

    # Panel B: ALL FOUR domains under matched Linux CUDA + identical strict sandbox_v2 contracts!
    specs = [
        ("A\n(CUDA, /16)", fleet["brick_a_v21_domain_a"]),
        ("B\n(MPS, /16)", fleet["brick_b_v21_domain_b"]),
        ("C\n(MPS, /8)", fleet["brick_c_concurrency"]),
        ("D\n(MPS, /8)", fleet["brick_d_traits_lifetimes"]),
    ]
    cats = [s[0] for s in specs]
    g0_pct, sl_pct, fl_pct = [], [], []
    g0_lbl, sl_lbl, fl_lbl = [], [], []
    for _, obj in specs:
        for arr_pct, arr_lbl, key in (
            (g0_pct, g0_lbl, "gen0_linux_cuda"),
            (sl_pct, sl_lbl, "solo_linux_cuda"),
            (fl_pct, fl_lbl, "fleet_4brick_linux_cuda"),
        ):
            pc = obj[key]["pass_count"]
            tot = obj[key]["total"]
            arr_pct.append(100.0 * pc / tot)
            arr_lbl.append(f"{pc}/{tot}")

    x2 = np.arange(len(cats)) * 1.22
    w2 = 0.31
    r1 = ax2.bar(x2 - w2, g0_pct, w2 * 0.88, label="Gen 0 (CUDA, signs=0)", color="#98a2b3")
    r2 = ax2.bar(x2, sl_pct, w2 * 0.88, label="Solo Brick (CUDA)", color=C_BLUE)
    r3 = ax2.bar(x2 + w2, fl_pct, w2 * 0.88, label="4-Brick Fleet (CUDA)", color=C_PINE)
    for bars, lbls in ((r1, g0_lbl), (r2, sl_lbl), (r3, fl_lbl)):
        for bar, lbl in zip(bars, lbls):
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 1.8, lbl,
                     ha="center", va="bottom", fontsize=5.9)

    ax2.set_title("(b) Live 4-Brick Fleet vs Matched CUDA Controls")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(cats, fontsize=7.6)
    ax2.set_ylabel("Strict Held-Out Pass Rate (%)")
    ax2.set_ylim(0, 114)
    ax2.grid(axis="y", alpha=0.25, lw=0.6)
    ax2.legend(loc="upper left", ncol=1, fontsize=6.9, frameon=True, framealpha=0.95, edgecolor="#d0d5dd")

    fig.tight_layout(pad=0.7)
    fig.savefig(FIG_DIR / "fig_federation_negmem.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / "fig_federation_negmem.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_fig1_architecture()
    make_fig2_kflo2_precision()
    make_fig3_federation_negmem()
    print("Regenerated zero-hardcoding vector PDF + PNG figures in", FIG_DIR)
