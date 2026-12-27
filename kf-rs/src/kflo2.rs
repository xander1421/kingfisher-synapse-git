//! Pure-Rust Zero-Float S283 KFLO v2 Engine & Cross-ISA Determinism Verifier.
//!
//! Bit-for-bit identical (`memcmp == 0`) to `s283_kflo2/kflo2_cpu.c`, `kflo2_cuda.cu`, and `kflo2_arm64`.
//! ZERO floating-point operations (`f32`/`f64`) anywhere in this module!
//! Security-hardened: validates SSH hostnames/filenames, validates input buffer before SCP,
//! uses `--` argument separators, per-call unique RAII temp dirs, and saturating integer math.

use crate::sha256::{sha256_bytes, sha256_two, to_hex};
use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

pub const KFLO2_MAGIC: &[u8; 4] = b"KFL2";
pub const KFLO2_VERSION: u32 = 2;
pub const KFLO2_MAX_BRICKS: u32 = 16;
pub const KFLO2_MAX_KEYS: u32 = 64;
pub const KFLO2_Q24_SHIFT: i32 = 24;
pub const KFLO2_MAX_SCALE_NUM: i64 = 1i64 << 32;

static TMP_SEQ: AtomicU64 = AtomicU64::new(0);

struct TempDirGuard(PathBuf);
impl Drop for TempDirGuard {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

pub fn validate_ssh_host(host: &str) -> Result<&str, String> {
    let h = host.trim();
    if h.is_empty() || h.len() > 64 {
        return Err("mac_host must be 1..64 characters".into());
    }
    let bytes = h.as_bytes();
    if !bytes[0].is_ascii_alphanumeric() {
        return Err("mac_host must start with an alphanumeric character (SSH option injection refused)".into());
    }
    if !bytes.iter().all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'-' | b'_')) {
        return Err("mac_host contains disallowed characters".into());
    }
    Ok(h)
}

fn validate_safe_filename(name: &str) -> Result<&str, String> {
    if name.is_empty() || name.len() > 128 || name == "." || name == ".." {
        return Err(format!("invalid filename: {name}"));
    }
    if !name.bytes().all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'-' | b'_')) {
        return Err(format!("unsafe filename characters rejected: {name}"));
    }
    Ok(name)
}

#[derive(Debug, Clone)]
pub struct Kflo2Header {
    pub version: u32,
    pub n_bricks: u32,
    pub hidden_dim: u32,
    pub out_dim: u32,
    pub rank: u32,
    pub scale_shift: u32,
    pub in_dim: u32,
    pub sha256: [u8; 32],
}

#[derive(Debug, Clone)]
pub struct Kflo2BrickDesc {
    pub n_keys: u32,
    pub sign: i32,
    pub scale_num: i64,
    pub qa: i32,
    pub qb: i32,
    pub off_keys: u64,
    pub off_taus: u64,
    pub off_a: u64,
    pub off_b: u64,
}

#[derive(Debug, Clone)]
pub struct Kflo2File {
    pub hdr: Kflo2Header,
    pub descs: Vec<Kflo2BrickDesc>,
    pub body: Vec<u8>,
}

fn rd_u32(b: &[u8], o: usize) -> u32 { u32::from_le_bytes([b[o], b[o + 1], b[o + 2], b[o + 3]]) }
fn rd_i32(b: &[u8], o: usize) -> i32 { i32::from_le_bytes([b[o], b[o + 1], b[o + 2], b[o + 3]]) }
fn rd_i64(b: &[u8], o: usize) -> i64 {
    i64::from_le_bytes([b[o], b[o + 1], b[o + 2], b[o + 3], b[o + 4], b[o + 5], b[o + 6], b[o + 7]])
}
fn rd_u64(b: &[u8], o: usize) -> u64 {
    u64::from_le_bytes([b[o], b[o + 1], b[o + 2], b[o + 3], b[o + 4], b[o + 5], b[o + 6], b[o + 7]])
}

pub fn parse_and_verify(raw: &[u8]) -> Result<Kflo2File, String> {
    if raw.len() < 64 {
        return Err("truncated header (< 64 bytes)".into());
    }
    if &raw[0..4] != KFLO2_MAGIC {
        return Err("bad magic (expected KFL2)".into());
    }
    let version = rd_u32(raw, 4);
    if version != KFLO2_VERSION {
        return Err(format!("unsupported version {version}"));
    }
    let mut expected_sha = [0u8; 32];
    expected_sha.copy_from_slice(&raw[32..64]);
    let actual_sha = sha256_two(&raw[0..32], &raw[64..]);
    if actual_sha != expected_sha {
        return Err(format!(
            "SHA-256 tamper mismatch: expected {}, got {}",
            to_hex(&expected_sha),
            to_hex(&actual_sha)
        ));
    }

    let n_bricks = rd_u32(raw, 8);
    let hidden_dim = rd_u32(raw, 12);
    let out_dim = rd_u32(raw, 16);
    let rank = rd_u32(raw, 20);
    let scale_shift = rd_u32(raw, 24);
    let raw_in = rd_u32(raw, 28);
    let in_dim = if raw_in == 0 { hidden_dim } else { raw_in };

    if n_bricks == 0 || n_bricks > KFLO2_MAX_BRICKS {
        return Err(format!("invalid n_bricks={n_bricks}"));
    }
    if hidden_dim == 0 || out_dim == 0 || rank == 0 || scale_shift > 48
        || hidden_dim > (1 << 20) || in_dim > (1 << 20) || out_dim > (1 << 20) || rank > 1024
    {
        return Err("invalid tensor dimensions or scale_shift".into());
    }

    let table_bytes = (n_bricks as usize) * 56;
    if 64 + table_bytes > raw.len() {
        return Err("truncated descriptor table".into());
    }
    let body_len = (raw.len() - 64 - table_bytes) as u64;
    let mut descs = Vec::with_capacity(n_bricks as usize);
    for b in 0..(n_bricks as usize) {
        let o = 64 + b * 56;
        let d = Kflo2BrickDesc {
            n_keys: rd_u32(raw, o),
            sign: rd_i32(raw, o + 4),
            scale_num: rd_i64(raw, o + 8),
            qa: rd_i32(raw, o + 16),
            qb: rd_i32(raw, o + 20),
            off_keys: rd_u64(raw, o + 24),
            off_taus: rd_u64(raw, o + 32),
            off_a: rd_u64(raw, o + 40),
            off_b: rd_u64(raw, o + 48),
        };
        if d.n_keys == 0 || d.n_keys > KFLO2_MAX_KEYS {
            return Err(format!("brick {b}: invalid n_keys={}", d.n_keys));
        }
        if d.sign < -1 || d.sign > 1 {
            return Err(format!("brick {b}: invalid sign={}", d.sign));
        }
        if d.qa < -32 || d.qa > 48 || d.qb < -32 || d.qb > 48 {
            return Err(format!("brick {b}: invalid qa/qb"));
        }
        if d.scale_num < -KFLO2_MAX_SCALE_NUM || d.scale_num > KFLO2_MAX_SCALE_NUM {
            return Err(format!("brick {b}: scale_num {} exceeds +-2^32 bound", d.scale_num));
        }
        if (d.off_keys & 3) != 0 || (d.off_taus & 3) != 0 || (d.off_a & 3) != 0 || (d.off_b & 3) != 0 {
            return Err(format!("brick {b}: unaligned descriptor offset"));
        }
        let sz_keys = (d.n_keys as u64) * (hidden_dim as u64) * 4;
        let sz_taus = (d.n_keys as u64) * 4;
        let sz_a = (in_dim as u64) * (rank as u64) * 4;
        let sz_b = (rank as u64) * (out_dim as u64) * 4;
        if d.off_keys > body_len || sz_keys > body_len - d.off_keys
            || d.off_taus > body_len || sz_taus > body_len - d.off_taus
            || d.off_a > body_len || sz_a > body_len - d.off_a
            || d.off_b > body_len || sz_b > body_len - d.off_b
        {
            return Err(format!("brick {b}: descriptor out of bounds"));
        }
        descs.push(d);
    }

    Ok(Kflo2File {
        hdr: Kflo2Header { version, n_bricks, hidden_dim, out_dim, rank, scale_shift, in_dim, sha256: expected_sha },
        descs,
        body: raw[64 + table_bytes..].to_vec(),
    })
}

fn isqrt_u128(mut x: u128) -> u64 {
    if x == 0 { return 0; }
    let mut r: u128 = 0;
    let mut bit: u128 = 1u128 << 126;
    while bit > x { bit >>= 2; }
    while bit != 0 {
        if x >= r + bit { x -= r + bit; r = (r >> 1) + bit; } else { r >>= 1; }
        bit >>= 2;
    }
    r as u64
}

fn sat_add_i64_sym(a: i64, b: i64) -> i64 {
    let s = (a as i128) + (b as i128);
    if s > i64::MAX as i128 { return i64::MAX; }
    if s < -(i64::MAX as i128) { return -i64::MAX; }
    s as i64
}

fn rshift_odd_i128(v: i128, sh: i32) -> i64 {
    if v == 0 { return 0; }
    let neg = v < 0;
    let mag: u128 = v.unsigned_abs();
    if sh <= 0 {
        let lsh = (-sh) as u32;
        if lsh >= 63 || mag > ((i64::MAX as u128) >> lsh) {
            return if neg { -i64::MAX } else { i64::MAX };
        }
        let q = (mag << lsh) as i64;
        return if neg { -q } else { q };
    }
    if sh >= 128 { return 0; }
    let half = 1u128 << ((sh - 1) as u32);
    let q = (mag.wrapping_add(half)) >> (sh as u32);
    if q > i64::MAX as u128 { return if neg { -i64::MAX } else { i64::MAX }; }
    if neg { -(q as i64) } else { q as i64 }
}

fn mul_rshift_odd_i128(acc: i128, scale_num: i64, sign: i32, sh: i32) -> i64 {
    if acc == 0 || scale_num == 0 || sign == 0 { return 0; }
    let neg = (acc < 0) ^ (scale_num < 0) ^ (sign < 0);
    let ma: u128 = acc.unsigned_abs();
    let ms: u64 = scale_num.unsigned_abs();
    let a_lo = ma as u64;
    let a_hi = (ma >> 64) as u64;
    let p0 = (a_lo as u128) * (ms as u128);
    let p1 = (a_hi as u128) * (ms as u128) + (p0 >> 64);
    let mut lo128 = ((p1 as u64 as u128) << 64) | (p0 as u64 as u128);
    let mut hi64 = (p1 >> 64) as u64;
    if sh <= 0 {
        let lsh = (-sh) as u32;
        if hi64 != 0 || lsh >= 63 || lo128 > ((i64::MAX as u128) >> lsh) {
            return if neg { -i64::MAX } else { i64::MAX };
        }
        let q = (lo128 << lsh) as i64;
        return if neg { -q } else { q };
    }
    if sh >= 192 { return 0; }
    if sh <= 128 {
        let half = 1u128 << ((sh - 1) as u32);
        let (new_lo, carry) = lo128.overflowing_add(half);
        lo128 = new_lo;
        if carry { hi64 = hi64.wrapping_add(1); }
    } else {
        hi64 = hi64.wrapping_add(1u64 << ((sh - 129) as u32));
    }
    let q_u64: u64 = if sh < 64 {
        let s = sh as u32;
        if (hi64 >> s) != 0 { return if neg { -i64::MAX } else { i64::MAX }; }
        let q128 = (lo128 >> s) | ((hi64 as u128) << (128 - s));
        if q128 > i64::MAX as u128 { return if neg { -i64::MAX } else { i64::MAX }; }
        q128 as u64
    } else if sh < 128 {
        let s = sh as u32;
        let q128 = (lo128 >> s) | ((hi64 as u128) << (128 - s));
        if q128 > i64::MAX as u128 { return if neg { -i64::MAX } else { i64::MAX }; }
        q128 as u64
    } else {
        let q = hi64 >> ((sh - 128) as u32);
        if q > i64::MAX as u64 { return if neg { -i64::MAX } else { i64::MAX }; }
        q
    };
    if neg { -(q_u64 as i64) } else { q_u64 as i64 }
}

fn udiv_u128_u64(num: u128, den: u64) -> u64 {
    let mut q: u128 = 0;
    let mut r: u128 = 0;
    let d = den as u128;
    for bit in (0..128).rev() {
        r = (r << 1) | ((num >> bit) & 1);
        if r >= d { r -= d; q |= 1u128 << bit; }
    }
    q as u64
}

fn compute_x_shift_i64(xs: &[i64]) -> i32 {
    let mut max_abs: u64 = 0;
    for &v in xs {
        let av = v.unsigned_abs();
        if av > max_abs { max_abs = av; }
    }
    if max_abs <= (1u64 << 29) { return 0; }
    let msb = 63 - (max_abs.leading_zeros() as i32);
    msb - 29
}

fn read_i32_slice(buf: &[u8], off: u64, count: usize) -> Vec<i32> {
    let start = off as usize;
    let mut v = Vec::with_capacity(count);
    for i in 0..count {
        v.push(rd_i32(buf, start + i * 4));
    }
    v
}

#[derive(Debug)]
pub struct Kflo2ExecResult {
    pub out_bytes: Vec<u8>,
    pub out_sha256: String,
    pub l1_sum: u128,
    pub qx: i32,
    pub margins: Vec<(i32, i32, bool)>,
}

pub fn execute_zero_fp(kf: &Kflo2File, in_raw: &[u8], sign_override: Option<&[i32]>) -> Result<Kflo2ExecResult, String> {
    let h = kf.hdr.hidden_dim as usize;
    let i_dim = kf.hdr.in_dim as usize;
    let o_dim = kf.hdr.out_dim as usize;
    let r_dim = kf.hdr.rank as usize;
    let exp_i32 = (2 * h + i_dim) * 4;
    let exp_i64 = 2 * h * 4 + i_dim * 8;
    if in_raw.len() != exp_i32 && in_raw.len() != exp_i64 {
        return Err(format!("input size {} != expected {} or {}", in_raw.len(), exp_i32, exp_i64));
    }
    let u = read_i32_slice(in_raw, 0, h);
    let mu = read_i32_slice(in_raw, (h * 4) as u64, h);
    let (x_scaled, x_shift): (Vec<i32>, i32) = if in_raw.len() == exp_i64 {
        let mut xi64 = Vec::with_capacity(i_dim);
        let base = 2 * h * 4;
        for idx in 0..i_dim { xi64.push(rd_i64(in_raw, base + idx * 8)); }
        let sh = compute_x_shift_i64(&xi64);
        let xs = xi64.iter().map(|&v| rshift_odd_i128(v as i128, sh) as i32).collect();
        (xs, sh)
    } else {
        (read_i32_slice(in_raw, (2 * h * 4) as u64, i_dim), 0)
    };

    let mut norm_sq: u128 = 0;
    for j in 0..h {
        let d = (u[j] as i64) - (mu[j] as i64);
        let ad = d.unsigned_abs() as u128;
        norm_sq = norm_sq.saturating_add(ad * ad);
    }
    let norm = isqrt_u128(norm_sq);
    let mut z = vec![0i32; h];
    if norm > 0 {
        for j in 0..h {
            let d = (u[j] as i64) - (mu[j] as i64);
            let neg = d < 0;
            let num = ((d.unsigned_abs() as u128) << (KFLO2_Q24_SHIFT as u32)) + ((norm >> 1) as u128);
            let q = udiv_u128_u64(num, norm) as i32;
            z[j] = if neg { -q } else { q };
        }
    }

    let mut accum = vec![0i64; o_dim];
    let mut margins = Vec::with_capacity(kf.descs.len());
    for (bi, bd) in kf.descs.iter().enumerate() {
        let sign = sign_override.and_then(|s| s.get(bi).copied()).unwrap_or(bd.sign);
        if sign < -1 || sign > 1 { return Err(format!("invalid sign override {sign}")); }
        let keys = read_i32_slice(&kf.body, bd.off_keys, (bd.n_keys as usize) * h);
        let taus = read_i32_slice(&kf.body, bd.off_taus, bd.n_keys as usize);
        let mut max_m: i64 = -i64::MAX;
        for k in 0..(bd.n_keys as usize) {
            let row = &keys[k * h..(k + 1) * h];
            let mut dot: i128 = 0;
            for j in 0..h { dot += (z[j] as i128) * (row[j] as i128); }
            let sim = rshift_odd_i128(dot, KFLO2_Q24_SHIFT);
            let m = sat_add_i64_sym(sim, -(taus[k] as i64));
            if m > max_m { max_m = m; }
        }
        let max_m_i32 = max_m.clamp(-(i32::MAX as i64), i32::MAX as i64) as i32;
        let fired = sign != 0 && max_m_i32 > 0;
        margins.push((sign, max_m_i32, fired));
        if !fired { continue; }

        let a_mat = read_i32_slice(&kf.body, bd.off_a, i_dim * r_dim);
        let b_mat = read_i32_slice(&kf.body, bd.off_b, r_dim * o_dim);
        let mut tmp_r = vec![0i64; r_dim];
        for r in 0..r_dim {
            let mut acc: i128 = 0;
            for i in 0..i_dim { acc += (x_scaled[i] as i128) * (a_mat[i * r_dim + r] as i128); }
            tmp_r[r] = rshift_odd_i128(acc, bd.qa);
        }
        let total_shift = bd.qb + (kf.hdr.scale_shift as i32) - x_shift;
        for o in 0..o_dim {
            let mut acc: i128 = 0;
            for r in 0..r_dim { acc += (tmp_r[r] as i128) * (b_mat[r * o_dim + o] as i128); }
            let delta = mul_rshift_odd_i128(acc, bd.scale_num, sign, total_shift);
            accum[o] = sat_add_i64_sym(accum[o], delta);
        }
    }

    let mut out_bytes = Vec::with_capacity(o_dim * 4);
    let mut l1: u128 = 0;
    for &v in &accum {
        let c = v.clamp(-(i32::MAX as i64), i32::MAX as i64) as i32;
        l1 += c.unsigned_abs() as u128;
        out_bytes.extend_from_slice(&c.to_le_bytes());
    }
    let out_sha256 = to_hex(&sha256_bytes(&out_bytes));
    Ok(Kflo2ExecResult { out_bytes, out_sha256, l1_sum: l1, qx: KFLO2_Q24_SHIFT - x_shift, margins })
}

#[derive(Debug)]
pub struct CrossIsaReport {
    pub modes_passed: usize,
    pub modes_total: usize,
    pub odd_symmetry: bool,
    pub dormant_zero: bool,
    pub tamper_header_refused: bool,
    pub tamper_payload_refused: bool,
    pub platforms: Vec<String>,
    pub active_both_sha: String,
    pub active_both_l1: u128,
    pub qx: i32,
    pub per_brick_margins: Vec<(i32, bool)>,
    pub mode_l1: Vec<(String, u128)>,
}

pub fn verify_cross_isa(
    kflo2_path: &Path,
    in_path: &Path,
    kflo_dir: &Path,
    mac_host: Option<&str>,
) -> Result<CrossIsaReport, String> {
    let raw = fs::read(kflo2_path).map_err(|e| format!("read kflo2: {e}"))?;
    let in_raw = fs::read(in_path).map_err(|e| format!("read input: {e}"))?;
    let kf = parse_and_verify(&raw)?;

    // Validate input buffer dimensions BEFORE any external process or SCP call (prevents file exfiltration!)
    let h = kf.hdr.hidden_dim as usize;
    let i_dim = kf.hdr.in_dim as usize;
    let exp_i32 = (2 * h + i_dim) * 4;
    let exp_i64 = 2 * h * 4 + i_dim * 8;
    if in_raw.len() != exp_i32 && in_raw.len() != exp_i64 {
        return Err(format!("input size {} != expected {} or {}", in_raw.len(), exp_i32, exp_i64));
    }

    let valid_mac = match mac_host {
        Some(mh) => Some(validate_ssh_host(mh)?),
        None => None,
    };

    let cpu_bin = if kflo_dir.join("kflo2_cpu").exists() {
        Some(kflo_dir.join("kflo2_cpu"))
    } else if kflo_dir.join("kflo2_arm64").exists() {
        Some(kflo_dir.join("kflo2_arm64"))
    } else {
        None
    };
    let cuda_bin = kflo_dir.join("kflo2_cuda");
    let has_cuda = cuda_bin.exists();
    if !has_cuda && env::var("KF_REQUIRE_CUDA").as_deref() == Ok("1") {
        return Err(format!("KF_REQUIRE_CUDA=1 but {} not found", cuda_bin.display()));
    }
    let mut platforms = vec!["rust_native".to_string()];
    if let Some(ref b) = cpu_bin {
        platforms.push(b.file_name().unwrap().to_string_lossy().into_owned());
    }
    if has_cuda { platforms.push("cuda_ongpu".to_string()); }
    if let Some(mh) = valid_mac { platforms.push(format!("mac_arm64:{mh}")); }
    if platforms.len() < 2 {
        return Err("cross-ISA verification requires at least 2 independent engines (build s283_kflo2/kflo2_cpu or kflo2_arm64)".into());
    }

    let seq = TMP_SEQ.fetch_add(1, Ordering::Relaxed);
    let nanos = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(0);
    let run_tag = format!("kf_ver_{}_{}_{}", std::process::id(), seq, nanos % 1_000_000_000);
    let tmp_guard = TempDirGuard(std::env::temp_dir().join(&run_tag));
    let tmp = &tmp_guard.0;
    fs::create_dir_all(tmp).map_err(|e| e.to_string())?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = fs::set_permissions(tmp, fs::Permissions::from_mode(0o700));
    }

    // Portable remote Mac directory: explicit KF_MAC_SYNC_DIR, or KF_MAC_REPO/s283_kflo2, or ~/synapse-git/s283_kflo2.
    let mac_sync_dir = env::var("KF_MAC_SYNC_DIR")
        .or_else(|_| env::var("KF_MAC_REPO").map(|r| format!("{}/s283_kflo2", r.trim_end_matches('/'))))
        .unwrap_or_else(|_| "$HOME/synapse-git/s283_kflo2".into());
    let mac_bin = env::var("KF_MAC_KFLO2_BIN")
        .unwrap_or_else(|_| format!("{mac_sync_dir}/kflo2_arm64"));
    let mac_kf_name = format!("{run_tag}.kflo2");
    let mac_in_name = format!("{run_tag}.in.bin");
    validate_safe_filename(&mac_kf_name)?;
    validate_safe_filename(&mac_in_name)?;

    if let Some(mh) = valid_mac {
        let local_kf = tmp.join(&mac_kf_name);
        let local_in = tmp.join(&mac_in_name);
        fs::write(&local_kf, &raw).map_err(|e| e.to_string())?;
        fs::write(&local_in, &in_raw).map_err(|e| e.to_string())?;
        // Resolve remote temp directory cleanly under /tmp so no repo dir gets cluttered and stdin/stdout never leak to MCP!
        let st = Command::new("scp")
            .stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null())
            .args(["-q", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "--"])
            .arg(&local_kf)
            .arg(&local_in)
            .arg(format!("{mh}:/tmp/"))
            .status().map_err(|e| e.to_string())?;
        if !st.success() { return Err(format!("scp to {mh} failed")); }
    }

    let n = kf.hdr.n_bricks as usize;
    let mut modes: Vec<(String, Vec<i32>)> = if n >= 2 {
        vec![
            ("both".into(), vec![1; n]),
            ("A_only".into(), { let mut v = vec![0; n]; v[0] = 1; v }),
            ("B_only".into(), { let mut v = vec![0; n]; v[1] = 1; v }),
            ("dormant".into(), vec![0; n]),
            ("A_negB".into(), { let mut v = vec![1; n]; v[1] = -1; v }),
            ("neg_both".into(), vec![-1; n]),
        ]
    } else {
        vec![("active".into(), vec![1]), ("dormant".into(), vec![0]), ("neg".into(), vec![-1])]
    };
    for bi in 2..n {
        let mut v = vec![0; n];
        v[bi] = 1;
        modes.push((format!("brick_{bi}_only"), v));
    }

    let mut modes_passed = 0usize;
    let mut active_both_bytes: Vec<u8> = Vec::new();
    let mut neg_both_bytes: Vec<u8> = Vec::new();
    let mut active_both_sha = String::new();
    let mut active_both_l1 = 0u128;
    let mut qx = 24;
    let mut dormant_zero = false;
    let mut per_brick_margins: Vec<(i32, bool)> = Vec::new();
    let mut mode_l1: Vec<(String, u128)> = Vec::new();

    for (mname, signs) in &modes {
        let csv: String = signs.iter().map(|s| s.to_string()).collect::<Vec<_>>().join(",");
        let r_res = execute_zero_fp(&kf, &in_raw, Some(signs))?;
        let mut all_eq = true;
        if let Some(ref cb) = cpu_bin {
            let o = tmp.join(format!("cpu_{mname}.bin"));
            let st = Command::new(cb)
                .stdin(Stdio::null())
                .args([kflo2_path.as_os_str(), in_path.as_os_str(), o.as_os_str(), std::ffi::OsStr::new(&csv)])
                .output().map_err(|e| e.to_string())?;
            if !st.status.success() || fs::read(&o).unwrap_or_default() != r_res.out_bytes { all_eq = false; }
        }
        if has_cuda {
            let o = tmp.join(format!("gpu_{mname}.bin"));
            let st = Command::new(&cuda_bin)
                .stdin(Stdio::null())
                .args([kflo2_path.as_os_str(), in_path.as_os_str(), o.as_os_str(), std::ffi::OsStr::new(&csv)])
                .output().map_err(|e| e.to_string())?;
            if !st.status.success() || fs::read(&o).unwrap_or_default() != r_res.out_bytes { all_eq = false; }
        }
        if let Some(mh) = valid_mac {
            let r_out = format!("{run_tag}_out_{mname}.bin");
            let rcmd = format!("{mac_bin} /tmp/{mac_kf_name} /tmp/{mac_in_name} /tmp/{r_out} {csv}");
            let st = Command::new("ssh")
                .stdin(Stdio::null())
                .args(["-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "--", mh, &rcmd])
                .output().map_err(|e| e.to_string())?;
            let omac = tmp.join(&r_out);
            let sc = Command::new("scp")
                .stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null())
                .args(["-q", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "--", &format!("{mh}:/tmp/{r_out}")])
                .arg(&omac)
                .status().map_err(|e| e.to_string())?;
            if !st.status.success() || !sc.success() || fs::read(&omac).unwrap_or_default() != r_res.out_bytes { all_eq = false; }
        }
        if all_eq { modes_passed += 1; }
        mode_l1.push((mname.clone(), r_res.l1_sum));
        if mname == "both" || mname == "active" {
            active_both_bytes = r_res.out_bytes.clone();
            active_both_sha = r_res.out_sha256.clone();
            active_both_l1 = r_res.l1_sum;
            qx = r_res.qx;
            per_brick_margins = r_res.margins.iter().map(|&(_, m, f)| (m, f)).collect();
        }
        if mname == "neg_both" || mname == "neg" { neg_both_bytes = r_res.out_bytes.clone(); }
        if mname == "dormant" { dormant_zero = r_res.l1_sum == 0; }
    }

    // Odd symmetry: (vb as i64) == -(va as i64) — guaranteed even at saturation via symmetric +-i32::MAX clamp
    let odd_symmetry = active_both_bytes.len() == neg_both_bytes.len() && active_both_bytes.chunks_exact(4).zip(neg_both_bytes.chunks_exact(4)).all(|(a, b)| {
        let va = i32::from_le_bytes([a[0], a[1], a[2], a[3]]) as i64;
        let vb = i32::from_le_bytes([b[0], b[1], b[2], b[3]]) as i64;
        vb == -va
    });

    let check_tamper = |idx: usize, tag: &str| -> bool {
        let mut bad = raw.clone();
        bad[idx] ^= 0x01;
        let rust_refused = parse_and_verify(&bad).is_err();
        let tp = tmp.join(format!("{run_tag}_tamper_{tag}.kflo2"));
        if fs::write(&tp, &bad).is_err() { return false; }
        let mut ok = rust_refused;
        if let Some(ref cb) = cpu_bin {
            let rc = Command::new(cb)
                .stdin(Stdio::null())
                .args([tp.as_os_str(), in_path.as_os_str(), tmp.join("t1.bin").as_os_str()])
                .output().ok().and_then(|o| o.status.code());
            ok &= rc == Some(2);
        }
        if has_cuda {
            let rc = Command::new(&cuda_bin)
                .stdin(Stdio::null())
                .args([tp.as_os_str(), in_path.as_os_str(), tmp.join("t2.bin").as_os_str()])
                .output().ok().and_then(|o| o.status.code());
            ok &= rc == Some(2);
        }
        if let Some(mh) = valid_mac {
            let tname = format!("{run_tag}_tamper_{tag}.kflo2");
            let scp_ok = Command::new("scp")
                .stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null())
                .args(["-q", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "--"])
                .arg(&tp)
                .arg(format!("{mh}:/tmp/{tname}"))
                .status().map(|s| s.success()).unwrap_or(false);
            if !scp_ok { return false; }
            let rcmd = format!("{mac_bin} /tmp/{tname} /tmp/{mac_in_name} /tmp/{run_tag}_t3.bin");
            let out = Command::new("ssh")
                .stdin(Stdio::null())
                .args(["-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "--", mh, &rcmd])
                .output().ok();
            let rc_ok = out.as_ref().and_then(|o| o.status.code()) == Some(2);
            let msg_ok = out.as_ref().map(|o| String::from_utf8_lossy(&o.stderr).contains("REFUSING")).unwrap_or(false);
            ok &= rc_ok && msg_ok;
        }
        ok
    };
    let tamper_header_refused = check_tamper(24, "hdr");
    let tamper_payload_refused = check_tamper(raw.len() - 1, "pay");

    // Clean up our unique remote temp artifacts on Mac with Stdio::null() (never corrupts MCP JSON-RPC!)
    if let Some(mh) = valid_mac {
        let rm_cmd = format!("rm -f /tmp/{run_tag}*");
        let _ = Command::new("ssh")
            .stdin(Stdio::null()).stdout(Stdio::null()).stderr(Stdio::null())
            .args(["-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "--", mh, &rm_cmd])
            .status();
    }

    Ok(CrossIsaReport {
        modes_passed, modes_total: modes.len(), odd_symmetry, dormant_zero,
        tamper_header_refused, tamper_payload_refused, platforms, active_both_sha, active_both_l1, qx,
        per_brick_margins, mode_l1,
    })
}
