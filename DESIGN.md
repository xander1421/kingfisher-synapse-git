# Design System — Kingfisher Precision Metrology Plate

## Visual World
**Precision Calibration Plate / Swiss Metrology Lab (Daylight Precision).**
Inspired by machined anodized calibration instruments (Mitutoyo, Rohde & Schwarz, Braun) on a sunlit dual-monitor Linux + Mac workstation. Light machined alabaster ground paired with one committed deep oxidized-slate structural field (`#10201C`) for the Studio navigation rail and first-viewport Calibration Bench.

## Tokens (`web/assets/tokens.css`)
- **Surfaces:**
  - `--bg: #f4f5f2` (ground)
  - `--bg-subtle: #ebeee8` (recessed tracks & scrollbars)
  - `--surface: #ffffff` (panels, tables, controls)
  - `--surface-muted: #f8f9f6` (table headers, panel heads)
  - `--border: #d5dbd3` / `--border-strong: #b6c0b4` (single elevation rule: crisp 1px borders, no ghost shadows)
- **Committed Deep Field:**
  - `--plate: #10201c` / `--plate-elevated: #172c27` / `--plate-border: #27443d`
  - `--plate-ink: #eef3f0` / `--plate-muted: #9eb3ab`
- **Foreground Ink (WCAG AA >= 4.5:1):**
  - `--ink: #111b18`, `--ink-secondary: #3c4b46`, `--ink-muted: #52635d`
- **Functional Signal Colors (Zero decorative use):**
  - `+1` Active / Pass: `--pos: #0b6e55` (`--pos-bg: #e2f4ee`, `--pos-on-plate: #3be0a8`)
  - `0` Dormant / Neutral: `--zero: #4f5d58` (`--zero-bg: #eaeeec`)
  - `-1` Negative Memory / Fail: `--neg: #b82d24` (`--neg-bg: #fdebe9`, `--neg-on-plate: #ff7c72`)
  - Cross-ISA Verified / Selection / Focus: `--ver: #1952c4` (`--ver-bg: #e7effd`, `--ver-on-plate: #7baeff`)

## Typography (Self-Hosted WOFF2 in `web/assets/fonts/`)
- **Display & Headings:** `Bricolage Grotesque` (500/600/700, tracking `-0.024em` to `-0.03em`, `text-wrap: balance`)
- **Body & UI:** `Public Sans` (400/500/600/700, `16px` base, `line-height: 1.55`, `tabular-nums` on metrics)
- **Code, Hashes, Timings, Opcodes:** `JetBrains Mono` (400/500/600, strictly for data/code)

## Signature Moves
- **Product Site (`/`):** First-viewport Live Calibration Bench wired directly to `/bricks`, `/bricks/sign`, and `/verify/kflo2`.
- **Brick Studio (`/studio`):** Zero-centered `L18` Cosine Margin Threshold Gauge (`-0.20 .. 0.00 .. +0.20`) inline in the Brick Rack beside `+1 / 0 / -1` sign toggles.

## Guardrails Enforced
- No eyebrow kickers, no section numbers, no gradient text, no glassmorphism, no one-sided border bars, no emoji icons (consistent 1.6-1.75px stroke inline SVGs only), zero horizontal overflow at `1440x900` and `390x844`.
