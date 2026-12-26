#!/usr/bin/env bash
# Kingfisher Synapse-Git Production Installer (Linux x86-64 CPU/CUDA & macOS Apple Silicon ARM64)
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OS="$(uname -s)"
BIN_DIR="${HOME}/.local/bin"
mkdir -p "$BIN_DIR"

echo "[1/4] Building & testing pure-std Rust kf + kf-mcp..."
(cd "$REPO_DIR/kf-rs" && cargo test && cargo build --release)

echo "[2/4] Building zero-FP S283 KFLO v2 native kernels..."
if [[ "$OS" == "Darwin" ]]; then
  (cd "$REPO_DIR/s283_kflo2" && cc -O3 -Wall -Wextra -o kflo2_arm64 kflo2_cpu.c)
else
  (cd "$REPO_DIR/s283_kflo2" && make kflo2_cpu)
  if command -v nvcc >/dev/null 2>&1; then
    (cd "$REPO_DIR/s283_kflo2" && make kflo2_cuda)
  else
    echo "  nvcc not found: built kflo2_cpu only (CPU zero-FP verified; skip kflo2_cuda)."
  fi
fi

echo "[3/4] Installing kf and kf-mcp symlinks into $BIN_DIR..."
ln -sf "$REPO_DIR/kf-rs/target/release/kf" "$BIN_DIR/kf"
ln -sf "$REPO_DIR/kf-rs/target/release/kf-mcp" "$BIN_DIR/kf-mcp"

echo "[4/4] Auditing 0 FP arithmetic opcodes in C + Rust execute_zero_fp..."
if [[ "$OS" == "Linux" ]] && command -v objdump >/dev/null 2>&1; then
  FP_RE='^(f(add|sub|mul|div|sqrt|com|ild|ist|ld|st|chs|abs|rnd)|v?(add|sub|mul|div|sqrt|cvt|comi|ucomi|max|min|rcp|rsqrt|round|dp|hadd|hsub|fmadd|fmsub|fnmadd|fnmsub)[0-9]*(ss|sd|ps|pd))'
  for BIN in "$REPO_DIR/kf-rs/target/release/kf" "$REPO_DIR/kf-rs/target/release/kf-mcp"; do
    INSNS=$(objdump -d --no-show-raw-insn "$BIN" | awk '/<.*execute_zero_fp.*>:/{flag=1;next} /^[0-9a-f]+ <.*>:/{flag=0} flag && /^[[:space:]]+[0-9a-f]+:/{print $2}')
    CNT=$(printf '%s\n' "$INSNS" | grep -c . || true)
    if [[ "$CNT" -lt 20 ]]; then
      echo "ERROR: non-vacuous check failed ($BIN execute_zero_fp had only $CNT insns)" >&2
      exit 2
    fi
    HITS=$(printf '%s\n' "$INSNS" | grep -E "$FP_RE" || true)
    if [[ -n "$HITS" ]]; then
      echo "ERROR: FP opcodes found in $BIN execute_zero_fp: $HITS" >&2
      exit 2
    fi
    echo "  Verified $BIN execute_zero_fp: $CNT insns, 0 FP arithmetic opcodes."
  done
  C_INSNS=$(objdump -d --no-show-raw-insn "$REPO_DIR/s283_kflo2/kflo2_cpu" | awk '/^[[:space:]]+[0-9a-f]+:/{print $2}')
  C_CNT=$(printf '%s\n' "$C_INSNS" | grep -c . || true)
  C_HITS=$(printf '%s\n' "$C_INSNS" | grep -E "$FP_RE" || true)
  if [[ "$C_CNT" -lt 50 || -n "$C_HITS" ]]; then
    echo "ERROR: kflo2_cpu audit failed (insns=$C_CNT hits=$C_HITS)" >&2
    exit 2
  fi
  echo "  Verified s283_kflo2/kflo2_cpu: $C_CNT insns, 0 FP arithmetic opcodes."
fi

echo ""
echo "Installed successfully:"
echo "  kf     -> $BIN_DIR/kf"
echo "  kf-mcp -> $BIN_DIR/kf-mcp"
echo "Start daemon + Website + Brick Studio:"
if [[ "$OS" == "Darwin" ]]; then
  echo "  kf serve --config $REPO_DIR/kf.mac.toml --port 8765"
else
  echo "  kf serve --config $REPO_DIR/kf.toml --port 8765"
fi
echo "Then open: http://127.0.0.1:8765/ and http://127.0.0.1:8765/studio"
