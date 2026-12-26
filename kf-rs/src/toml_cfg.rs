//! Minimal `kf.toml` manifest parser (`[anchor]` + `[[bricks]]`) — zero external crates.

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
    pub python_bin: Option<String>,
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
            python_bin: None,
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

    for raw_line in text.lines() {
        let line = strip_comment(raw_line).trim();
        if line.is_empty() { continue; }
        if line == "[[bricks]]" {
            if let Some(b) = cur_brick.take() { cfg.bricks.push(b); }
            section = "bricks".into();
            cur_brick = Some(BrickSpec { name: String::new(), path: String::new(), sha256: None, sign: 1 });
            continue;
        }
        if line.starts_with('[') && line.ends_with(']') {
            if let Some(b) = cur_brick.take() { cfg.bricks.push(b); }
            section = line[1..line.len() - 1].trim().to_string();
            continue;
        }
        if let Some((k, v)) = line.split_once('=') {
            let key = k.trim();
            let val = unquote(v);
            if section == "anchor" {
                match key {
                    "model_id" => cfg.model_id = val,
                    "model_path" => cfg.model_path = val,
                    "device" => cfg.device = val,
                    "gate_mode" => cfg.gate_mode = val,
                    "window_size" => cfg.window_size = val.parse().unwrap_or(48),
                    "window_stride" => cfg.window_stride = val.parse().unwrap_or(24),
                    "python_bin" => cfg.python_bin = Some(val),
                    _ => {}
                }
            } else if section == "bricks" {
                if let Some(ref mut b) = cur_brick {
                    match key {
                        "name" => b.name = val,
                        "path" => {
                            let p = PathBuf::from(&val);
                            b.path = if p.is_absolute() { val } else { base_dir.join(p).to_string_lossy().into_owned() };
                        }
                        "sha256" => b.sha256 = if val.is_empty() { None } else { Some(val) },
                        "sign" => b.sign = val.parse().unwrap_or(1),
                        _ => {}
                    }
                }
            }
        }
    }
    if let Some(b) = cur_brick.take() { cfg.bricks.push(b); }
    Ok(cfg)
}
