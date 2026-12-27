//! Minimal `kf.toml` manifest parser (`[anchor]` + `[[bricks]]`) — zero external crates.
//!
//! Security: strictly rejects unknown keys (prevents typos like `sha265` dropping SHA pinning),
//! rejects `python_bin` (prevents arbitrary code execution from untrusted repo manifests),
//! and requires exact integer signs in `{-1, 0, 1}`.

use std::fs;
use std::path::{Path, PathBuf};

#[derive(Debug, Clone)]
pub struct BrickSpec {
    pub name: String,
    pub path: String,
    pub sha256: Option<String>,
    pub sign: i32,
}

#[derive(Debug, Clone)]
pub struct KfConfig {
    pub model_id: String,
    pub model_path: String,
    pub device: String,
    pub gate_mode: String,
    pub window_size: usize,
    pub window_stride: usize,
    pub bricks: Vec<BrickSpec>,
}

impl Default for KfConfig {
    fn default() -> Self {
        Self {
            model_id: "Qwen/Qwen3-4B".into(),
            model_path: String::new(),
            device: "auto".into(),
            gate_mode: "mean".into(),
            window_size: 48,
            window_stride: 24,
            bricks: Vec::new(),
        }
    }
}

fn unquote(val: &str) -> String {
    let t = val.trim();
    if t.len() >= 2 && ((t.starts_with('"') && t.ends_with('"')) || (t.starts_with('\'') && t.ends_with('\''))) {
        t[1..t.len() - 1].to_string()
    } else {
        t.to_string()
    }
}

fn strip_comment(line: &str) -> &str {
    let mut in_q = false;
    let mut qch = '"';
    for (i, ch) in line.char_indices() {
        if !in_q && (ch == '"' || ch == '\'') { in_q = true; qch = ch; }
        else if in_q && ch == qch { in_q = false; }
        else if !in_q && ch == '#' { return &line[..i]; }
    }
    line
}

pub fn load_kf_toml(path: &Path) -> Result<KfConfig, String> {
    let text = fs::read_to_string(path).map_err(|e| format!("read {}: {e}", path.display()))?;
    let base_dir = path.parent().unwrap_or_else(|| Path::new("."));
    let mut cfg = KfConfig::default();
    let mut section = String::new();
    let mut cur_brick: Option<BrickSpec> = None;

    for (line_no, raw_line) in text.lines().enumerate() {
        let ln = line_no + 1;
        let line = strip_comment(raw_line).trim();
        if line.is_empty() { continue; }
        if line.starts_with("[[") && line.ends_with("]]") {
            let sec = line[2..line.len() - 2].trim();
            if sec != "bricks" {
                return Err(format!("line {ln}: unsupported array table [[{sec}]]"));
            }
            if let Some(b) = cur_brick.take() { cfg.bricks.push(b); }
            section = "bricks".into();
            cur_brick = Some(BrickSpec { name: String::new(), path: String::new(), sha256: None, sign: 1 });
            continue;
        }
        if line.starts_with('[') && line.ends_with(']') {
            if let Some(b) = cur_brick.take() { cfg.bricks.push(b); }
            let sec = line[1..line.len() - 1].trim().to_string();
            if sec != "anchor" {
                return Err(format!("line {ln}: unsupported section [{sec}]"));
            }
            section = sec;
            continue;
        }
        let Some((k, v)) = line.split_once('=') else {
            return Err(format!("line {ln}: expected key = value"));
        };
        let key = k.trim();
        let raw_v = v.trim();
        let val = unquote(raw_v);
        if section == "anchor" {
            match key {
                "model_id" => cfg.model_id = val,
                "model_path" => cfg.model_path = val,
                "device" => cfg.device = val,
                "gate_mode" => {
                    if val != "mean" && val != "window" {
                        return Err(format!("line {ln}: invalid gate_mode '{val}' (expected 'mean' or 'window')"));
                    }
                    cfg.gate_mode = val;
                }
                "window_size" => {
                    cfg.window_size = val.parse().map_err(|_| format!("line {ln}: invalid window_size '{val}'"))?;
                }
                "window_stride" => {
                    cfg.window_stride = val.parse().map_err(|_| format!("line {ln}: invalid window_stride '{val}'"))?;
                }
                "python_bin" => {
                    return Err(format!("line {ln}: python_bin in kf.toml is disallowed for security; use --python or KF_PYTHON"));
                }
                other => return Err(format!("line {ln}: unknown [anchor] key '{other}'")),
            }
        } else if section == "bricks" {
            let Some(ref mut b) = cur_brick else {
                return Err(format!("line {ln}: key outside [[bricks]]"));
            };
            match key {
                "name" => b.name = val,
                "path" => {
                    let p = PathBuf::from(&val);
                    b.path = if p.is_absolute() { val } else { base_dir.join(p).to_string_lossy().into_owned() };
                }
                "sha256" => {
                    if val.len() != 64 || !val.bytes().all(|b| b.is_ascii_hexdigit()) {
                        return Err(format!("line {ln}: sha256 must be 64 hex chars (got '{val}')"));
                    }
                    if b.sha256.is_some() {
                        return Err(format!("line {ln}: duplicate sha256 key in [[bricks]]"));
                    }
                    b.sha256 = Some(val.to_ascii_lowercase());
                }
                "sign" => {
                    let s: i32 = raw_v.parse().map_err(|_| format!("line {ln}: sign must be exact integer -1, 0, or 1 (got '{raw_v}')"))?;
                    if !(-1..=1).contains(&s) {
                        return Err(format!("line {ln}: sign out of range ({s}); expected -1, 0, or 1"));
                    }
                    b.sign = s;
                }
                other => return Err(format!("line {ln}: unknown [[bricks]] key '{other}'")),
            }
        } else {
            return Err(format!("line {ln}: key '{key}' outside any [anchor] or [[bricks]] section"));
        }
    }
    if let Some(b) = cur_brick.take() { cfg.bricks.push(b); }
    for (idx, b) in cfg.bricks.iter().enumerate() {
        if b.name.trim().is_empty() {
            return Err(format!("[[bricks]] entry #{}: missing non-empty name", idx + 1));
        }
        if b.path.trim().is_empty() {
            return Err(format!("[[bricks]] entry `{}`: missing non-empty path", b.name));
        }
    }
    Ok(cfg)
}
