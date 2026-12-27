//! `kf` — Hardened Pure-Rust Kingfisher Synapse-Git CLI, Production Web/Studio Daemon (`kf serve`),
//! Brick Forge supervisor, & Zero-FP S283 KFLO v2 cross-ISA verifier.

use kf_rs::http_ipc::{
    check_origin_and_host, http_json_call, read_http_request, write_http_bytes,
    write_http_empty, write_http_head, write_http_json,
};
use kf_rs::json::{parse_json, Json};
use kf_rs::kflo2::{parse_and_verify, validate_ssh_host, verify_cross_isa};
use kf_rs::sha256::{sha256_file, to_hex};
use kf_rs::toml_cfg::{load_kf_toml, KfConfig};
use std::collections::BTreeMap;
use std::env;
use std::fs;
use std::io::{BufRead, BufReader, Read, Seek, SeekFrom, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicBool, AtomicU64, AtomicUsize, Ordering};
use std::sync::mpsc::{self, Receiver};
use std::sync::{Arc, Mutex, MutexGuard, RwLock};
use std::thread;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

const MAX_ACTIVE_CONNS: usize = 64;
const MAX_RUSTC_CONNS: usize = 4;
const MAX_FORGE_DRY_RUNS: usize = 2;
const MAX_SHA_CACHE: usize = 256;
const MAX_FORGE_HISTORY: usize = 32;
const MAX_LOG_TAIL_BYTES: u64 = 16 * 1024;
const BACKEND_CALL_TIMEOUT: Duration = Duration::from_secs(180);
const BACKEND_INIT_TIMEOUT: Duration = Duration::from_secs(1800);

static FORGE_SEQ: AtomicU64 = AtomicU64::new(0);
static RUSTC_ACTIVE: AtomicUsize = AtomicUsize::new(0);
static FORGE_DRY_ACTIVE: AtomicUsize = AtomicUsize::new(0);

fn lock_ok<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|e| e.into_inner())
}

struct ConnGuard(Arc<AtomicUsize>);
impl Drop for ConnGuard {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::Relaxed);
    }
}

struct StaticGuard(&'static AtomicUsize);
impl Drop for StaticGuard {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::Relaxed);
    }
}

struct BackendProc {
    child: Child,
    stdin: ChildStdin,
    rx: Receiver<Result<String, String>>,
    alive: Arc<AtomicBool>,
    req_seq: u64,
}

impl Drop for BackendProc {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

impl BackendProc {
    fn spawn(python_bin: &str, script_path: &Path, alive: Arc<AtomicBool>) -> Result<Self, String> {
        let mut child = Command::new(python_bin)
            .arg("-u")
            .arg(script_path)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::inherit())
            .spawn()
            .map_err(|e| format!("spawn backend ({python_bin} {}): {e}", script_path.display()))?;
        let stdin = child.stdin.take().ok_or("no backend stdin")?;
        let stdout = child.stdout.take().ok_or("no backend stdout")?;
        let (tx, rx) = mpsc::channel();
        let alive_bg = Arc::clone(&alive);
        thread::spawn(move || {
            let mut reader = BufReader::new(stdout);
            let mut buf = String::new();
            loop {
                buf.clear();
                match reader.read_line(&mut buf) {
                    Ok(0) => {
                        alive_bg.store(false, Ordering::SeqCst);
                        let _ = tx.send(Err("backend EOF (worker exited)".into()));
                        break;
                    }
                    Ok(_) => {
                        if tx.send(Ok(buf.clone())).is_err() { break; }
                    }
                    Err(e) => {
                        alive_bg.store(false, Ordering::SeqCst);
                        let _ = tx.send(Err(format!("read backend: {e}")));
                        break;
                    }
                }
            }
        });
        alive.store(true, Ordering::SeqCst);
        Ok(Self { child, stdin, rx, alive, req_seq: 0 })
    }

    fn kill_dead(&mut self) {
        self.alive.store(false, Ordering::SeqCst);
        let _ = self.child.kill();
        let _ = self.child.wait();
    }

    fn call(&mut self, req: &Json) -> Result<Json, String> {
        self.call_with_timeout(req, BACKEND_CALL_TIMEOUT)
    }

    fn call_with_timeout(&mut self, req: &Json, timeout: Duration) -> Result<Json, String> {
        if !self.alive.load(Ordering::SeqCst) {
            return Err("backend worker is dead (restart daemon)".into());
        }
        self.req_seq += 1;
        let rid = self.req_seq as i64;
        let mut req_with_id = req.clone();
        if let Json::Obj(ref mut m) = req_with_id {
            m.insert("_req_id".into(), Json::Int(rid));
        }
        let line = req_with_id.to_json_string();
        if let Err(e) = writeln!(self.stdin, "{line}") {
            self.kill_dead();
            return Err(format!("write backend: {e}"));
        }
        if let Err(e) = self.stdin.flush() {
            self.kill_dead();
            return Err(format!("flush backend: {e}"));
        }
        let resp_line = match self.rx.recv_timeout(timeout) {
            Ok(Ok(l)) => l,
            Ok(Err(e)) => {
                self.kill_dead();
                return Err(e);
            }
            Err(_) => {
                self.kill_dead();
                return Err(format!("backend timed out (>{}s); worker killed", timeout.as_secs()));
            }
        };
        let mut parsed = parse_json(resp_line.trim()).map_err(|e| {
            self.kill_dead();
            format!("corrupt backend JSON (worker killed): {e}")
        })?;
        match parsed {
            Json::Obj(ref mut m) => {
                let got_id = m.remove("_req_id").and_then(|v| v.as_i64());
                if got_id != Some(rid) {
                    self.kill_dead();
                    return Err(format!("backend IPC framing mismatch: expected req_id={rid}, got {got_id:?}; worker killed"));
                }
            }
            _ => {
                self.kill_dead();
                return Err("backend IPC protocol violation: expected JSON object reply; worker killed".into());
            }
        }
        Ok(parsed)
    }

    fn poll_alive(&mut self) -> bool {
        if let Ok(Some(_)) = self.child.try_wait() {
            self.alive.store(false, Ordering::SeqCst);
            return false;
        }
        self.alive.load(Ordering::SeqCst)
    }
}

#[derive(Clone)]
struct ForgeJob {
    id: String,
    brick_name: String,
    corpus: String,
    dry_run: bool,
    status: String,
    out_path: String,
    report_path: String,
    log_path: String,
    started_unix: u64,
    finished_unix: Option<u64>,
    exit_code: Option<i32>,
    sha256: Option<String>,
    error: Option<String>,
}

struct ServerCtx {
    backend: Option<Mutex<BackendProc>>,
    backend_alive: Arc<AtomicBool>,
    rack_snapshot: RwLock<Json>,
    repo_root: PathBuf,
    web_dir: PathBuf,
    py_bin: String,
    kflo_dir: PathBuf,
    default_mac: Option<String>,
    allow_remote: bool,
    anchor_cfg: KfConfig,
    sha_cache: Mutex<BTreeMap<(String, u64, u64), String>>,
    forge_jobs: Arc<Mutex<BTreeMap<String, ForgeJob>>>,
    forge_gpu_busy: Arc<AtomicBool>,
}

fn now_unix() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0)
}

fn find_repo_root() -> PathBuf {
    if let Ok(d) = env::var("KF_HOME") {
        let p = PathBuf::from(d);
        if p.join("kf_backend.py").exists() { return p; }
    }
    if let Ok(exe) = env::current_exe() {
        for anc in exe.ancestors() {
            if anc.join("kf_backend.py").exists() { return anc.to_path_buf(); }
        }
    }
    if let Ok(cwd) = env::current_dir() {
        for anc in cwd.ancestors() {
            if anc.join("kf_backend.py").exists() { return anc.to_path_buf(); }
        }
    }
    PathBuf::from(".")
}

fn default_python(repo: &Path, cli_override: Option<&str>) -> String {
    if let Some(p) = cli_override {
        if Path::new(p).exists() { return p.to_string(); }
    }
    if let Ok(p) = env::var("KF_PYTHON") {
        if Path::new(&p).exists() { return p; }
    }
    let venv_py = repo.join(".venv/bin/python3");
    if venv_py.exists() {
        return venv_py.to_string_lossy().into_owned();
    }
    "python3".into()
}

fn resolve_kflo_dir(repo: &Path) -> PathBuf {
    let primary = repo.join("s283_kflo2");
    if primary.join("kflo2_cpu").exists() || primary.join("kflo2_arm64").exists() {
        return primary;
    }
    let sync = repo.join("s283_kflo2_sync");
    if sync.join("kflo2_arm64").exists() || sync.join("kflo2_cpu").exists() {
        return sync;
    }
    primary
}

fn toml_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '\\' => out.push_str("\\\\"),
            '"' => out.push_str("\\\""),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c => out.push(c),
        }
    }
    out
}

fn usage() {
    eprintln!(
"kf — Kingfisher Synapse-Git native Rust CLI, Web/Studio Daemon, & zero-FP KFLO v2 verifier

USAGE:
  kf inspect <file.kflo2 | file.kfbrick>
  kf verify <file.kflo2> <input.bin> [--kflo-dir DIR] [--mac HOST]
  kf serve [--config kf.toml] [--host 127.0.0.1] [--port 8765] [--web-dir DIR] [--no-model] [--allow-remote] [--python BIN] [--kflo-dir DIR] [--mac HOST]
  kf list [--url URL]
  kf mount <name> <path.kfbrick> [--sha256 HEX] [--sign -1|0|1] [--nocache] [--url URL]
  kf set-sign <name> <-1|0|1> [--url URL]
  kf unmount <name> [--url URL]
  kf generate <prompt> [--system MSG] [--max-tokens N] [--temperature F] [--force-brick NAME]... [--url URL]
  kf forge [args...]   (CLI passthrough to kf_brick_forge.py — compiler-verified brick creator)
  kf train [args...]   (CLI-only passthrough to rsi_v21_virgin_worker.py)"
    );
}

fn cmd_inspect(args: &[String]) -> i32 {
    if args.is_empty() { usage(); return 2; }
    let p = Path::new(&args[0]);
    let raw = match fs::read(p) {
        Ok(b) => b,
        Err(e) => { eprintln!("error reading {}: {e}", p.display()); return 2; }
    };
    let is_kflo2_ext = p.extension().and_then(|e| e.to_str()) == Some("kflo2");
    if is_kflo2_ext || (raw.len() >= 4 && &raw[0..4] == b"KFL2") {
        match parse_and_verify(&raw) {
            Ok(kf) => {
                let mut bricks_j = Vec::new();
                for (i, d) in kf.descs.iter().enumerate() {
                    bricks_j.push(Json::obj(vec![
                        ("index", Json::Int(i as i64)),
                        ("n_keys", Json::Int(d.n_keys as i64)),
                        ("sign", Json::Int(d.sign as i64)),
                        ("scale_num", Json::Int(d.scale_num)),
                        ("qa", Json::Int(d.qa as i64)),
                        ("qb", Json::Int(d.qb as i64)),
                    ]));
                }
                let out = Json::obj(vec![
                    ("format", Json::Str("s283_kflo2".into())),
                    ("path", Json::Str(p.display().to_string())),
                    ("size_bytes", Json::Int(raw.len() as i64)),
                    ("sha256_verified", Json::Bool(true)),
                    ("sha256", Json::Str(to_hex(&kf.hdr.sha256))),
                    ("n_bricks", Json::Int(kf.hdr.n_bricks as i64)),
                    ("hidden_dim", Json::Int(kf.hdr.hidden_dim as i64)),
                    ("in_dim", Json::Int(kf.hdr.in_dim as i64)),
                    ("out_dim", Json::Int(kf.hdr.out_dim as i64)),
                    ("rank", Json::Int(kf.hdr.rank as i64)),
                    ("scale_shift", Json::Int(kf.hdr.scale_shift as i64)),
                    ("bricks", Json::Arr(bricks_j)),
                ]);
                println!("{}", out.to_json_string());
                0
            }
            Err(e) => { eprintln!("REFUSING invalid/tampered .kflo2: {e}"); 2 }
        }
    } else {
        let dig = kf_rs::sha256::sha256_bytes(&raw);
        let out = Json::obj(vec![
            ("format", Json::Str("kfbrick_or_blob".into())),
            ("path", Json::Str(p.display().to_string())),
            ("size_bytes", Json::Int(raw.len() as i64)),
            ("sha256", Json::Str(to_hex(&dig))),
        ]);
        println!("{}", out.to_json_string());
        0
    }
}

fn report_to_json(r: &kf_rs::kflo2::CrossIsaReport) -> Json {
    let ok = r.modes_passed == r.modes_total
        && r.odd_symmetry
        && r.dormant_zero
        && r.active_both_l1 > 0
        && r.platforms.len() >= 2
        && r.tamper_header_refused
        && r.tamper_payload_refused;
    let margins_j = r.per_brick_margins.iter().enumerate().map(|(i, &(m, f))| {
        Json::obj(vec![
            ("brick_index", Json::Int(i as i64)),
            ("margin_q24", Json::Int(m as i64)),
            ("fired", Json::Bool(f)),
        ])
    }).collect();
    let mode_l1_j = r.mode_l1.iter().map(|(k, v)| (k.as_str(), Json::Str(v.to_string()))).collect();
    Json::obj(vec![
        ("ok", Json::Bool(ok)),
        ("modes_passed", Json::Int(r.modes_passed as i64)),
        ("modes_total", Json::Int(r.modes_total as i64)),
        ("odd_symmetry", Json::Bool(r.odd_symmetry)),
        ("dormant_zero", Json::Bool(r.dormant_zero)),
        ("active_non_zero", Json::Bool(r.active_both_l1 > 0)),
        ("tamper_header_refused", Json::Bool(r.tamper_header_refused)),
        ("tamper_payload_refused", Json::Bool(r.tamper_payload_refused)),
        ("qx", Json::Int(r.qx as i64)),
        ("active_both_sha256", Json::Str(r.active_both_sha.clone())),
        ("active_both_l1", Json::Str(r.active_both_l1.to_string())),
        ("platforms", Json::Arr(r.platforms.iter().map(|s| Json::Str(s.clone())).collect())),
        ("per_brick_margins", Json::Arr(margins_j)),
        ("mode_l1", Json::obj(mode_l1_j)),
    ])
}

fn cmd_verify(args: &[String]) -> i32 {
    if args.len() < 2 { usage(); return 2; }
    let kflo2_path = PathBuf::from(&args[0]);
    let in_path = PathBuf::from(&args[1]);
    let repo = find_repo_root();
    let mut kflo_dir = resolve_kflo_dir(&repo);
    let mut mac_host: Option<String> = None;
    let mut i = 2;
    while i < args.len() {
        match args[i].as_str() {
            "--kflo-dir" if i + 1 < args.len() => { kflo_dir = PathBuf::from(&args[i + 1]); i += 2; }
            "--mac" if i + 1 < args.len() => { mac_host = Some(args[i + 1].clone()); i += 2; }
            other => { eprintln!("unknown or incomplete flag for `kf verify`: {other}"); return 2; }
        }
    }
    match verify_cross_isa(&kflo2_path, &in_path, &kflo_dir, mac_host.as_deref()) {
        Ok(rep) => {
            let j = report_to_json(&rep);
            let passed = j.get("ok").and_then(|v| v.as_bool()).unwrap_or(false);
            println!("{}", j.to_json_string());
            if passed { 0 } else { 2 }
        }
        Err(e) => {
            eprintln!("verify failed: {e}");
            2
        }
    }
}

fn mime_for(path: &Path) -> &'static str {
    match path.extension().and_then(|e| e.to_str()).unwrap_or("") {
        "html" => "text/html; charset=utf-8",
        "css" => "text/css; charset=utf-8",
        "js" => "application/javascript; charset=utf-8",
        "json" => "application/json; charset=utf-8",
        "svg" => "image/svg+xml",
        "png" => "image/png",
        "jpg" | "jpeg" => "image/jpeg",
        "woff2" => "font/woff2",
        "ico" => "image/x-icon",
        "toml" | "txt" | "md" => "text/plain; charset=utf-8",
        _ => "application/octet-stream",
    }
}

fn serve_static(stream: &mut TcpStream, web_dir: &Path, rel: &str, head_only: bool) -> bool {
    if rel.contains("..") || rel.contains('\\') {
        write_http_json(stream, 403, "Forbidden", r#"{"ok":false,"error":"path traversal denied"}"#);
        return true;
    }
    let candidate = web_dir.join(rel.trim_start_matches('/'));
    let canon_root = match fs::canonicalize(web_dir) {
        Ok(p) => p,
        Err(_) => return false,
    };
    let canon_file = match fs::canonicalize(&candidate) {
        Ok(p) => p,
        Err(_) => return false,
    };
    if !canon_file.starts_with(&canon_root) || !canon_file.is_file() {
        write_http_json(stream, 403, "Forbidden", r#"{"ok":false,"error":"forbidden path"}"#);
        return true;
    }
    match fs::read(&canon_file) {
        Ok(bytes) => {
            if head_only {
                write_http_head(stream, 200, "OK", mime_for(&canon_file), bytes.len());
            } else {
                write_http_bytes(stream, 200, "OK", mime_for(&canon_file), &bytes);
            }
            true
        }
        Err(_) => false,
    }
}

fn update_snapshot_locked(ctx: &ServerCtx, proc: &mut BackendProc) -> Result<(), String> {
    let r = proc.call(&Json::obj(vec![("op", Json::Str("list".into()))]))?;
    if r.get("ok").and_then(|v| v.as_bool()) != Some(true) {
        return Err("backend list refresh returned ok=false".into());
    }
    if let Ok(mut w) = ctx.rack_snapshot.write() {
        *w = r;
    }
    Ok(())
}

fn read_snapshot(ctx: &ServerCtx) -> Json {
    ctx.rack_snapshot.read().map(|g| g.clone()).unwrap_or_else(|e| e.into_inner().clone())
}

fn cached_sha256(ctx: &ServerCtx, path: &Path) -> Result<(String, u64), String> {
    let md = fs::metadata(path).map_err(|e| e.to_string())?;
    let sz = md.len();
    let mt = md.modified().ok().and_then(|t| t.duration_since(UNIX_EPOCH).ok()).map(|d| d.as_secs()).unwrap_or(0);
    let key = (path.to_string_lossy().into_owned(), sz, mt);
    if let Some(hit) = lock_ok(&ctx.sha_cache).get(&key).cloned() {
        return Ok((hit, sz));
    }
    let dig = to_hex(&sha256_file(path).map_err(|e| e.to_string())?);
    let mut cache = lock_ok(&ctx.sha_cache);
    if cache.len() >= MAX_SHA_CACHE {
        cache.clear();
    }
    cache.insert(key, dig.clone());
    Ok((dig, sz))
}

fn build_catalog(ctx: &ServerCtx) -> Json {
    // Non-blocking: reads cached rack snapshot instead of contending on GPU mutex!
    let snap = read_snapshot(ctx);
    let mut mounted_by_path: BTreeMap<String, (String, i64)> = BTreeMap::new();
    if let Some(Json::Arr(arr)) = snap.get("bricks") {
        for item in arr {
            let p = item.get("path").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let nm = item.get("name").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let sg = item.get("sign").and_then(|v| v.as_i64()).unwrap_or(1);
            if !p.is_empty() { mounted_by_path.insert(p, (nm, sg)); }
        }
    }

    let mut entries: Vec<Json> = Vec::new();
    for dir_name in ["bricks", "v21_bricks"] {
        let dir = ctx.repo_root.join(dir_name);
        let Ok(rd) = fs::read_dir(&dir) else { continue };
        let mut files: Vec<PathBuf> = rd.filter_map(|e| e.ok().map(|x| x.path()))
            .filter(|p| p.extension().and_then(|e| e.to_str()) == Some("kfbrick"))
            .collect();
        files.sort();
        for fp in files {
            let abs = fs::canonicalize(&fp).unwrap_or_else(|_| fp.clone());
            let abs_s = abs.to_string_lossy().into_owned();
            let stem = fp.file_stem().and_then(|s| s.to_str()).unwrap_or("brick").to_string();
            let (sha, sz) = match cached_sha256(ctx, &abs) {
                Ok(v) => v,
                Err(_) => continue,
            };
            let mounted_info = mounted_by_path.get(&abs_s);
            let report_path = fp.with_extension("report.json");
            let report_j = fs::read_to_string(&report_path).ok().and_then(|t| parse_json(&t).ok());
            let suggested_name = if stem.contains("brick_A_v21_s42") { "domain_a_linux".to_string() }
                else if stem.contains("brick_B_v21_s42") { "domain_b_mac".to_string() }
                else if stem.contains("concurrency") { "domain_c_concurrency".to_string() }
                else if stem.contains("traits_lifetimes") { "domain_d_traits_lifetimes".to_string() }
                else { stem.clone() };
            let domain_tag = if stem.contains("brick_A") { "Rust Slice/Vec/Map Mutability (CUDA)" }
                else if stem.contains("brick_B") { "Rust Interior Mutability & Cells (MPS)" }
                else if stem.contains("concurrency") { "Rust Concurrency, Arc<Mutex>, mpsc, Atomics" }
                else if stem.contains("traits_lifetimes") { "Rust Lifetimes, dyn Trait, From/? & Bounds" }
                else { "Custom Forged .kfbrick" };
            let mut pairs = vec![
                ("collection", Json::Str(dir_name.into())),
                ("file", Json::Str(fp.file_name().unwrap().to_string_lossy().into_owned())),
                ("path", Json::Str(abs_s)),
                ("suggested_name", Json::Str(suggested_name)),
                ("domain", Json::Str(domain_tag.into())),
                ("sha256", Json::Str(sha)),
                ("size_bytes", Json::Int(sz as i64)),
                ("mounted", Json::Bool(mounted_info.is_some())),
            ];
            if let Some((mnm, sg)) = mounted_info {
                pairs.push(("mounted_name", Json::Str(mnm.clone())));
                pairs.push(("sign", Json::Int(*sg)));
            }
            if let Some(rj) = report_j {
                pairs.push(("report", rj));
            }
            entries.push(Json::obj(pairs));
        }
    }
    Json::obj(vec![
        ("ok", Json::Bool(true)),
        ("count", Json::Int(entries.len() as i64)),
        ("catalog", Json::Arr(entries)),
    ])
}

fn validate_http_mount_path(ctx: &ServerCtx, raw_path: &str) -> Result<String, String> {
    let p = PathBuf::from(raw_path);
    if p.extension().and_then(|e| e.to_str()) != Some("kfbrick") {
        return Err("HTTP mount path must end with .kfbrick".into());
    }
    let canon = fs::canonicalize(&p).map_err(|e| format!("cannot resolve brick path: {e}"))?;
    if !canon.is_file() {
        return Err("brick path is not a regular file".into());
    }
    let allowed = [
        fs::canonicalize(ctx.repo_root.join("bricks")).ok(),
        fs::canonicalize(ctx.repo_root.join("v21_bricks")).ok(),
    ];
    if !allowed.iter().flatten().any(|dir| canon.starts_with(dir)) {
        return Err("HTTP mount restricted to repo bricks/ and v21_bricks/ directories".into());
    }
    Ok(canon.to_string_lossy().into_owned())
}

fn run_rustc_sandbox_check(ctx: &ServerCtx, code: &str) -> Json {
    let t0 = Instant::now();
    let py_code = r#"
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from sandbox_v2 import compile_and_run_verified_v2
src = sys.stdin.read()
with tempfile.TemporaryDirectory(prefix="kf_studio_rustc_") as ts:
    ok, st, msg = compile_and_run_verified_v2(src, Path(ts), "studio_check")
print(json.dumps({"ok": bool(ok), "stage": str(st), "message": str(msg)[:2000]}))
"#;
    let mut child = match Command::new(&ctx.py_bin)
        .args(["-c", py_code, &ctx.repo_root.to_string_lossy()])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
    {
        Ok(c) => c,
        Err(e) => return Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(format!("spawn rustc sandbox: {e}")))]),
    };
    if let Some(mut sin) = child.stdin.take() {
        let _ = sin.write_all(code.as_bytes());
    }
    let out = match child.wait_with_output() {
        Ok(o) => o,
        Err(e) => return Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e.to_string()))]),
    };
    let elapsed_ms = t0.elapsed().as_millis() as i64;
    let stdout_s = String::from_utf8_lossy(&out.stdout);
    match parse_json(stdout_s.trim()) {
        Ok(Json::Obj(mut m)) => {
            m.insert("elapsed_ms".into(), Json::Int(elapsed_ms));
            Json::Obj(m)
        }
        _ => Json::obj(vec![
            ("ok", Json::Bool(false)),
            ("stage", Json::Str("harness_error".into())),
            ("elapsed_ms", Json::Int(elapsed_ms)),
            ("message", Json::Str(String::from_utf8_lossy(&out.stderr).into_owned())),
        ]),
    }
}

fn sanitize_ident(raw: &str, field: &str) -> Result<String, String> {
    let s = raw.trim();
    if s.is_empty() || s.len() > 48 {
        return Err(format!("{field} must be 1..48 chars"));
    }
    if !s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-') {
        return Err(format!("{field} must match [a-zA-Z0-9_-]+"));
    }
    Ok(s.to_string())
}

fn validate_custom_tasks(val: &Json) -> Result<(), String> {
    let Json::Arr(items) = val else {
        return Err("custom_tasks must be a JSON array".into());
    };
    if items.is_empty() || items.len() > 64 {
        return Err("custom_tasks must contain 1..64 tasks".into());
    }
    for (idx, it) in items.iter().enumerate() {
        let id = it.get("id").and_then(|v| v.as_str()).unwrap_or("");
        sanitize_ident(id, &format!("custom_tasks[{idx}].id"))?;
        let buggy = it.get("buggy").and_then(|v| v.as_str()).unwrap_or("");
        if buggy.trim().is_empty() {
            return Err(format!("custom_tasks[{idx}].buggy must be non-empty"));
        }
    }
    Ok(())
}

fn start_forge_job(ctx: &Arc<ServerCtx>, req_j: &Json) -> (u16, &'static str, Json) {
    let raw_name = req_j.get("brick_name").and_then(|v| v.as_str()).unwrap_or("");
    let brick_name = match sanitize_ident(raw_name, "brick_name") {
        Ok(n) => n,
        Err(e) => return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
    };
    let corpus_req = req_j.get("corpus").and_then(|v| v.as_str()).unwrap_or("concurrency").to_string();
    let dry_run = req_j.get("dry_run").and_then(|v| v.as_bool()).unwrap_or(true);
    let overwrite = req_j.get("overwrite").and_then(|v| v.as_bool()).unwrap_or(false);
    let epochs = req_j.get("epochs").and_then(|v| v.as_i64()).unwrap_or(4).clamp(1, 8);
    let device = req_j.get("device").and_then(|v| v.as_str()).unwrap_or("auto").to_string();
    if !matches!(device.as_str(), "auto" | "cuda" | "mps" | "cpu") {
        return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("invalid device".into()))]));
    }
    let out_path = ctx.repo_root.join("bricks").join(format!("{brick_name}.kfbrick"));
    if !dry_run && !overwrite && out_path.exists() {
        return (409, "Conflict", Json::obj(vec![
            ("ok", Json::Bool(false)),
            ("error", Json::Str(format!("brick '{}' already exists; pass overwrite=true or choose a new name", out_path.display()))),
        ]));
    }

    if !dry_run {
        if ctx.forge_gpu_busy.compare_exchange(false, true, Ordering::SeqCst, Ordering::SeqCst).is_err() {
            return (409, "Conflict", Json::obj(vec![
                ("ok", Json::Bool(false)),
                ("error", Json::Str("a full GPU/MPS forge job is already running; wait for it to finish".into())),
            ]));
        }
    } else {
        let prev_dry = FORGE_DRY_ACTIVE.fetch_add(1, Ordering::SeqCst);
        if prev_dry >= MAX_FORGE_DRY_RUNS {
            FORGE_DRY_ACTIVE.fetch_sub(1, Ordering::SeqCst);
            return (429, "Too Many Requests", Json::obj(vec![
                ("ok", Json::Bool(false)),
                ("error", Json::Str("too many concurrent forge dry-run jobs".into())),
            ]));
        }
    }

    let release_slot = |dry: bool| {
        if dry { FORGE_DRY_ACTIVE.fetch_sub(1, Ordering::SeqCst); }
        else { ctx.forge_gpu_busy.store(false, Ordering::SeqCst); }
    };

    let jobs_dir = ctx.repo_root.join("bricks").join("jobs");
    if let Err(e) = fs::create_dir_all(&jobs_dir) {
        release_slot(dry_run);
        return (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e.to_string()))]));
    }
    let ts = now_unix();
    let seq = FORGE_SEQ.fetch_add(1, Ordering::Relaxed);
    let job_id = format!("forge_{brick_name}_{ts}_{seq}");
    let report_path = jobs_dir.join(format!("{job_id}.report.json"));
    let log_path = jobs_dir.join(format!("{job_id}.log"));

    let corpus_arg = if corpus_req == "custom" {
        let Some(tasks) = req_j.get("custom_tasks") else {
            release_slot(dry_run);
            return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("custom corpus requires custom_tasks array".into()))]));
        };
        if let Err(e) = validate_custom_tasks(tasks) {
            release_slot(dry_run);
            return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))]));
        }
        let cp = jobs_dir.join(format!("{job_id}.corpus.json"));
        let doc = Json::obj(vec![("discover", tasks.clone()), ("test", Json::Arr(vec![]))]);
        if let Err(e) = fs::write(&cp, doc.to_json_string()) {
            release_slot(dry_run);
            return (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e.to_string()))]));
        }
        cp.to_string_lossy().into_owned()
    } else if matches!(corpus_req.as_str(), "concurrency" | "traits_lifetimes") {
        corpus_req.clone()
    } else {
        release_slot(dry_run);
        return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("corpus must be concurrency, traits_lifetimes, or custom".into()))]));
    };

    let job = ForgeJob {
        id: job_id.clone(),
        brick_name: brick_name.clone(),
        corpus: corpus_req,
        dry_run,
        status: "running".into(),
        out_path: out_path.to_string_lossy().into_owned(),
        report_path: report_path.to_string_lossy().into_owned(),
        log_path: log_path.to_string_lossy().into_owned(),
        started_unix: ts,
        finished_unix: None,
        exit_code: None,
        sha256: None,
        error: None,
    };
    {
        let mut jobs = lock_ok(&ctx.forge_jobs);
        // Evict ONLY finished jobs by oldest started_unix (never drop a running job!)
        while jobs.len() >= MAX_FORGE_HISTORY {
            let oldest_finished = jobs.values()
                .filter(|j| j.status != "running")
                .min_by_key(|j| j.started_unix)
                .map(|j| j.id.clone());
            if let Some(k) = oldest_finished { jobs.remove(&k); } else { break; }
        }
        jobs.insert(job_id.clone(), job);
    }

    let ctx_bg = Arc::clone(ctx);
    let jid_bg = job_id.clone();
    let out_bg = out_path.clone();
    let rep_bg = report_path.clone();
    let log_bg = log_path.clone();
    let mid = ctx.anchor_cfg.model_id.clone();
    let mp = if ctx.anchor_cfg.model_path.is_empty() { mid.clone() } else { ctx.anchor_cfg.model_path.clone() };

    thread::spawn(move || {
        let mut finish_err: Option<String> = None;
        let rc = match fs::File::create(&log_bg).and_then(|f| f.try_clone().map(|e| (f, e))) {
            Ok((log_f, log_err)) => {
                let script = ctx_bg.repo_root.join("kf_brick_forge.py");
                let mut cmd = Command::new(&ctx_bg.py_bin);
                cmd.arg("-u")
                    .arg(&script)
                    .args([
                        "--corpus", &corpus_arg,
                        "--brick-name", &brick_name,
                        "--out", &out_bg.to_string_lossy(),
                        "--report", &rep_bg.to_string_lossy(),
                        "--model-id", &mid,
                        "--model-path", &mp,
                        "--device", &device,
                        "--epochs", &epochs.to_string(),
                    ]);
                if dry_run { cmd.arg("--dry-run"); }
                cmd.stdout(Stdio::from(log_f)).stderr(Stdio::from(log_err));
                match cmd.status() {
                    Ok(st) => st.code().unwrap_or(1),
                    Err(e) => { finish_err = Some(format!("spawn failed: {e}")); 127 }
                }
            }
            Err(e) => { finish_err = Some(format!("log file error: {e}")); 1 }
        };
        let sha = if rc == 0 && !dry_run && out_bg.exists() {
            sha256_file(&out_bg).ok().map(|d| to_hex(&d))
        } else {
            None
        };
        if let Some(j) = lock_ok(&ctx_bg.forge_jobs).get_mut(&jid_bg) {
            j.status = if rc == 0 { "completed".into() } else { "failed".into() };
            j.finished_unix = Some(now_unix());
            j.exit_code = Some(rc);
            j.sha256 = sha;
            j.error = finish_err;
        }
        if dry_run {
            FORGE_DRY_ACTIVE.fetch_sub(1, Ordering::SeqCst);
        } else {
            ctx_bg.forge_gpu_busy.store(false, Ordering::SeqCst);
        }
    });

    (200, "OK", Json::obj(vec![
        ("ok", Json::Bool(true)),
        ("job_id", Json::Str(job_id)),
        ("status", Json::Str("running".into())),
        ("dry_run", Json::Bool(dry_run)),
    ]))
}

fn read_log_tail(path: &str) -> String {
    let Ok(mut f) = fs::File::open(path) else { return String::new(); };
    let len = f.metadata().map(|m| m.len()).unwrap_or(0);
    if len > MAX_LOG_TAIL_BYTES {
        let _ = f.seek(SeekFrom::End(-(MAX_LOG_TAIL_BYTES as i64)));
    }
    let mut buf = Vec::new();
    let _ = f.take(MAX_LOG_TAIL_BYTES).read_to_end(&mut buf);
    let txt = String::from_utf8_lossy(&buf);
    let lines: Vec<&str> = txt.lines().collect();
    let start = lines.len().saturating_sub(60);
    lines[start..].join("\n")
}

fn forge_status_json(ctx: &ServerCtx) -> Json {
    let jobs: Vec<ForgeJob> = lock_ok(&ctx.forge_jobs).values().cloned().collect();
    let mut arr = Vec::new();
    for j in jobs.into_iter().rev() {
        let log_tail = read_log_tail(&j.log_path);
        let report_j = fs::read_to_string(&j.report_path).ok().and_then(|t| parse_json(&t).ok());
        let mut pairs = vec![
            ("id", Json::Str(j.id)),
            ("brick_name", Json::Str(j.brick_name)),
            ("corpus", Json::Str(j.corpus)),
            ("dry_run", Json::Bool(j.dry_run)),
            ("status", Json::Str(j.status)),
            ("out_path", Json::Str(j.out_path)),
            ("started_unix", Json::Int(j.started_unix as i64)),
            ("log_tail", Json::Str(log_tail)),
        ];
        if let Some(fu) = j.finished_unix { pairs.push(("finished_unix", Json::Int(fu as i64))); }
        if let Some(ec) = j.exit_code { pairs.push(("exit_code", Json::Int(ec as i64))); }
        if let Some(sh) = j.sha256 { pairs.push(("sha256", Json::Str(sh))); }
        if let Some(er) = j.error { pairs.push(("error", Json::Str(er))); }
        if let Some(rj) = report_j { pairs.push(("report", rj)); }
        arr.push(Json::obj(pairs));
    }
    Json::obj(vec![("ok", Json::Bool(true)), ("jobs", Json::Arr(arr))])
}

fn render_live_toml(ctx: &ServerCtx) -> String {
    let mut s = String::new();
    s.push_str("# Live exported Kingfisher Synapse-Git manifest (kf.toml)\n\n[anchor]\n");
    s.push_str(&format!("model_id = \"{}\"\n", toml_escape(&ctx.anchor_cfg.model_id)));
    if !ctx.anchor_cfg.model_path.is_empty() {
        s.push_str(&format!("model_path = \"{}\"\n", toml_escape(&ctx.anchor_cfg.model_path)));
    }
    s.push_str(&format!("device = \"{}\"\n", toml_escape(&ctx.anchor_cfg.device)));
    s.push_str(&format!("gate_mode = \"{}\"\n", toml_escape(&ctx.anchor_cfg.gate_mode)));
    s.push_str(&format!("window_size = {}\n", ctx.anchor_cfg.window_size));
    s.push_str(&format!("window_stride = {}\n", ctx.anchor_cfg.window_stride));
    let snap = read_snapshot(ctx);
    if let Some(Json::Arr(bricks)) = snap.get("bricks") {
        for br in bricks {
            let nm = br.get("name").and_then(|v| v.as_str()).unwrap_or("");
            let p = br.get("path").and_then(|v| v.as_str()).unwrap_or("");
            let sha = br.get("sha256").and_then(|v| v.as_str()).unwrap_or("");
            let sg = br.get("sign").and_then(|v| v.as_i64()).unwrap_or(1);
            s.push_str("\n[[bricks]]\n");
            s.push_str(&format!("name = \"{}\"\n", toml_escape(nm)));
            s.push_str(&format!("path = \"{}\"\n", toml_escape(p)));
            s.push_str(&format!("sha256 = \"{}\"\n", toml_escape(sha)));
            s.push_str(&format!("sign = {sg}\n"));
        }
    }
    s
}

fn cmd_serve(args: &[String]) -> i32 {
    let repo = find_repo_root();
    let mut cfg_path: Option<PathBuf> = None;
    let mut host = "127.0.0.1".to_string();
    let mut port: u16 = 8765;
    let mut py_override: Option<String> = None;
    let mut kflo_dir = resolve_kflo_dir(&repo);
    let mut web_dir = repo.join("web");
    let mut default_mac: Option<String> = None;
    let mut no_model = false;
    let mut allow_remote = false;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--config" | "-c" if i + 1 < args.len() => { cfg_path = Some(PathBuf::from(&args[i + 1])); i += 2; }
            "--host" if i + 1 < args.len() => { host = args[i + 1].clone(); i += 2; }
            "--port" | "-p" if i + 1 < args.len() => {
                match args[i + 1].parse::<u16>() {
                    Ok(p) if p > 0 => { port = p; i += 2; }
                    _ => { eprintln!("invalid --port: {}", args[i + 1]); return 2; }
                }
            }
            "--python" if i + 1 < args.len() => { py_override = Some(args[i + 1].clone()); i += 2; }
            "--kflo-dir" if i + 1 < args.len() => { kflo_dir = PathBuf::from(&args[i + 1]); i += 2; }
            "--web-dir" if i + 1 < args.len() => { web_dir = PathBuf::from(&args[i + 1]); i += 2; }
            "--mac" if i + 1 < args.len() => {
                match validate_ssh_host(&args[i + 1]) {
                    Ok(h) => { default_mac = Some(h.to_string()); i += 2; }
                    Err(e) => { eprintln!("invalid --mac host: {e}"); return 2; }
                }
            }
            "--no-model" => { no_model = true; i += 1; }
            "--allow-remote" => { allow_remote = true; i += 1; }
            other => { eprintln!("unknown or incomplete flag for `kf serve`: {other}"); return 2; }
        }
    }

    let is_loopback = matches!(host.as_str(), "127.0.0.1" | "localhost" | "::1");
    if !is_loopback && !allow_remote {
        eprintln!("REFUSING non-loopback --host {host} without --allow-remote (kf serve has no built-in auth)");
        return 2;
    }

    let cfg = if let Some(ref cp) = cfg_path {
        match load_kf_toml(cp) {
            Ok(c) => c,
            Err(e) => { eprintln!("failed to load {}: {e}", cp.display()); return 2; }
        }
    } else if Path::new("kf.toml").exists() {
        match load_kf_toml(Path::new("kf.toml")) {
            Ok(c) => c,
            Err(e) => { eprintln!("failed to load ./kf.toml: {e}"); return 2; }
        }
    } else {
        KfConfig::default()
    };

    let py_bin = default_python(&repo, py_override.as_deref());
    let cfg_bricks_snap: Vec<Json> = cfg.bricks.iter().map(|b| {
        Json::obj(vec![
            ("name", Json::Str(b.name.clone())),
            ("path", Json::Str(b.path.clone())),
            ("sha256", Json::Str(b.sha256.clone().unwrap_or_default())),
            ("sign", Json::Int(b.sign as i64)),
        ])
    }).collect();
    let mut initial_snap = Json::obj(vec![
        ("ok", Json::Bool(true)),
        ("model_id", Json::Str(cfg.model_id.clone())),
        ("device", Json::Str("no_model".into())),
        ("gate_mode", Json::Str(cfg.gate_mode.clone())),
        ("bricks", Json::Arr(cfg_bricks_snap)),
    ]);

    let backend_alive = Arc::new(AtomicBool::new(false));
    let backend_opt = if no_model {
        eprintln!("[kf serve] running in --no-model web/catalog/verify mode");
        None
    } else {
        let backend_script = repo.join("kf_backend.py");
        let mut proc = match BackendProc::spawn(&py_bin, &backend_script, Arc::clone(&backend_alive)) {
            Ok(p) => p,
            Err(e) => { eprintln!("{e}"); return 2; }
        };
        let resolved_model_path = if !cfg.model_path.is_empty() {
            cfg.model_path.clone()
        } else {
            env::var("KF_MODEL_PATH")
                .ok()
                .map(|s| s.trim().to_string())
                .filter(|s| !s.is_empty())
                .unwrap_or_else(|| cfg.model_id.clone())
        };
        let init_req = Json::obj(vec![
            ("op", Json::Str("init".into())),
            ("model_id", Json::Str(cfg.model_id.clone())),
            ("model_path", Json::Str(resolved_model_path)),
            ("device", Json::Str(cfg.device.clone())),
            ("gate_mode", Json::Str(cfg.gate_mode.clone())),
            ("window_size", Json::Int(cfg.window_size as i64)),
            ("window_stride", Json::Int(cfg.window_stride as i64)),
        ]);
        match proc.call_with_timeout(&init_req, BACKEND_INIT_TIMEOUT) {
            Ok(r) if r.get("ok").and_then(|v| v.as_bool()) == Some(true) => {
                eprintln!("[kf serve] anchor ready: {}", r.to_json_string());
            }
            Ok(r) => { eprintln!("[kf serve] anchor init failed: {}", r.to_json_string()); return 2; }
            Err(e) => { eprintln!("[kf serve] anchor init error: {e}"); return 2; }
        }
        for b in &cfg.bricks {
            if b.name.is_empty() || b.path.is_empty() { continue; }
            let mut pairs = vec![
                ("op", Json::Str("mount".into())),
                ("name", Json::Str(b.name.clone())),
                ("path", Json::Str(b.path.clone())),
                ("sign", Json::Int(b.sign as i64)),
            ];
            if let Some(ref s) = b.sha256 { pairs.push(("sha256", Json::Str(s.clone()))); }
            match proc.call(&Json::obj(pairs)) {
                Ok(r) if r.get("ok").and_then(|v| v.as_bool()) == Some(true) => {
                    eprintln!("[kf serve] mounted `{}`: {}", b.name, r.to_json_string());
                }
                Ok(r) => { eprintln!("[kf serve] REFUSING startup: mount `{}` failed: {}", b.name, r.to_json_string()); return 2; }
                Err(e) => { eprintln!("[kf serve] mount `{}` error: {e}", b.name); return 2; }
            }
        }
        if let Ok(r) = proc.call(&Json::obj(vec![("op", Json::Str("list".into()))])) {
            initial_snap = r;
        }
        Some(Mutex::new(proc))
    };

    let addr = if host.contains(':') && !host.starts_with('[') {
        format!("[{host}]:{port}")
    } else {
        format!("{host}:{port}")
    };
    let listener = match TcpListener::bind(&addr) {
        Ok(l) => l,
        Err(e) => { eprintln!("[kf serve] bind {addr} failed: {e}"); return 2; }
    };
    eprintln!("[kf serve] listening on http://{addr}  |  Website: http://{addr}/  |  Studio: http://{addr}/studio");

    let ctx = Arc::new(ServerCtx {
        backend: backend_opt,
        backend_alive,
        rack_snapshot: RwLock::new(initial_snap),
        repo_root: repo,
        web_dir,
        py_bin,
        kflo_dir,
        default_mac,
        allow_remote,
        anchor_cfg: cfg,
        sha_cache: Mutex::new(BTreeMap::new()),
        forge_jobs: Arc::new(Mutex::new(BTreeMap::new())),
        forge_gpu_busy: Arc::new(AtomicBool::new(false)),
    });
    let active_conns = Arc::new(AtomicUsize::new(0));

    for stream_res in listener.incoming() {
        let mut stream = match stream_res { Ok(s) => s, Err(_) => continue };
        let prev = active_conns.fetch_add(1, Ordering::Relaxed);
        if prev >= MAX_ACTIVE_CONNS {
            active_conns.fetch_sub(1, Ordering::Relaxed);
            write_http_json(&mut stream, 503, "Service Unavailable", r#"{"ok":false,"error":"too many concurrent connections"}"#);
            continue;
        }
        let guard_counter = Arc::clone(&active_conns);
        let ctx = Arc::clone(&ctx);
        let spawn_res = thread::Builder::new().spawn(move || {
            let _cg = ConnGuard(guard_counter);
            let req = match read_http_request(&mut stream) {
                Ok(r) => r,
                Err(e) => {
                    write_http_json(&mut stream, e.status, e.reason, &Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e.msg))]).to_json_string());
                    return;
                }
            };
            if !check_origin_and_host(&req, ctx.allow_remote) {
                write_http_json(&mut stream, 403, "Forbidden", r#"{"ok":false,"error":"cross-origin or mismatched Host/Origin refused"}"#);
                return;
            }
            if req.method == "OPTIONS" {
                write_http_empty(&mut stream, 204, "No Content");
                return;
            }
            if req.method == "GET" || req.method == "HEAD" {
                let head_only = req.method == "HEAD";
                if req.path == "/" || req.path == "/index.html" {
                    if serve_static(&mut stream, &ctx.web_dir, "index.html", head_only) { return; }
                } else if req.path == "/studio" || req.path == "/studio/" || req.path == "/studio.html" {
                    if serve_static(&mut stream, &ctx.web_dir, "studio.html", head_only) { return; }
                } else if req.path == "/favicon.ico" || req.path == "/favicon.svg" {
                    if serve_static(&mut stream, &ctx.web_dir, "assets/favicon.svg", head_only) { return; }
                } else if let Some(rel) = req.path.strip_prefix("/assets/") {
                    if serve_static(&mut stream, &ctx.web_dir, &format!("assets/{rel}"), head_only) { return; }
                } else if req.path == "/api/config/toml" {
                    let toml_txt = render_live_toml(&ctx);
                    if head_only {
                        write_http_head(&mut stream, 200, "OK", "text/plain; charset=utf-8", toml_txt.len());
                    } else {
                        write_http_bytes(&mut stream, 200, "OK", "text/plain; charset=utf-8", toml_txt.as_bytes());
                    }
                    return;
                }
            }
            let (status, reason, body_json) = handle_api(req.method.as_str(), req.path.as_str(), &req.body, &ctx);
            write_http_json(&mut stream, status, reason, &body_json.to_json_string());
        });
        if spawn_res.is_err() {
            active_conns.fetch_sub(1, Ordering::Relaxed);
        }
    }
    0
}

fn require_backend<'a>(ctx: &'a ServerCtx) -> Result<&'a Mutex<BackendProc>, (u16, &'static str, Json)> {
    ctx.backend.as_ref().ok_or_else(|| {
        (503, "Service Unavailable", Json::obj(vec![
            ("ok", Json::Bool(false)),
            ("error", Json::Str("kf serve is running in --no-model mode (restart without --no-model for live GPU/MPS inference)".into())),
        ]))
    })
}

fn handle_api(method: &str, path: &str, body: &str, ctx: &Arc<ServerCtx>) -> (u16, &'static str, Json) {
    let parsed = if body.trim().is_empty() { Ok(Json::obj(vec![])) } else { parse_json(body) };
    let req_j = match parsed {
        Ok(j) => j,
        Err(e) => return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
    };

    match (method, path) {
        // Non-blocking health & rack reads (never starve behind GPU generation, yet detect dead Python worker)
        ("GET", "/health") => {
            if let Some(ref b_mtx) = ctx.backend {
                if let Ok(mut b) = b_mtx.try_lock() {
                    let _ = b.poll_alive();
                }
                if !ctx.backend_alive.load(Ordering::SeqCst) {
                    return (503, "Service Unavailable", Json::obj(vec![
                        ("ok", Json::Bool(false)),
                        ("pong", Json::Bool(false)),
                        ("mode", Json::Str("backend_dead".into())),
                        ("error", Json::Str("python backend worker exited".into())),
                    ]));
                }
                (200, "OK", Json::obj(vec![("ok", Json::Bool(true)), ("pong", Json::Bool(true)), ("mode", Json::Str("live".into()))]))
            } else {
                (200, "OK", Json::obj(vec![("ok", Json::Bool(true)), ("pong", Json::Bool(true)), ("mode", Json::Str("no_model".into()))]))
            }
        }
        ("GET", "/bricks") => {
            if ctx.backend.is_some() && !ctx.backend_alive.load(Ordering::SeqCst) {
                return (503, "Service Unavailable", Json::obj(vec![
                    ("ok", Json::Bool(false)),
                    ("error", Json::Str("python backend worker exited".into())),
                ]));
            }
            (200, "OK", read_snapshot(ctx))
        }
        ("GET", "/api/catalog") => (200, "OK", build_catalog(ctx)),
        ("GET", "/api/forge/corpora") => (200, "OK", Json::obj(vec![
            ("ok", Json::Bool(true)),
            ("corpora", Json::Arr(vec![
                Json::obj(vec![
                    ("id", Json::Str("concurrency".into())),
                    ("title", Json::Str("Rust Concurrency & Thread Safety".into())),
                    ("discover", Json::Int(12)),
                    ("test", Json::Int(8)),
                    ("summary", Json::Str("Arc<Mutex<T>>, mpsc channels, std::thread::scope, AtomicUsize/AtomicBool".into())),
                ]),
                Json::obj(vec![
                    ("id", Json::Str("traits_lifetimes".into())),
                    ("title", Json::Str("Rust Lifetimes, Traits & Error Conversion".into())),
                    ("discover", Json::Int(12)),
                    ("test", Json::Int(8)),
                    ("summary", Json::Str("Explicit 'a lifetimes, Box<dyn Trait>, From/? propagation, generic bounds".into())),
                ]),
            ])),
        ])),
        ("POST", "/api/forge/start") => start_forge_job(ctx, &req_j),
        ("GET", "/api/forge/status") => (200, "OK", forge_status_json(ctx)),
        ("POST", "/api/rustc_check") => {
            let code = req_j.get("code").and_then(|v| v.as_str()).unwrap_or("");
            if code.trim().is_empty() {
                return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("code is required".into()))]));
            }
            let prev = RUSTC_ACTIVE.fetch_add(1, Ordering::SeqCst);
            if prev >= MAX_RUSTC_CONNS {
                RUSTC_ACTIVE.fetch_sub(1, Ordering::SeqCst);
                return (429, "Too Many Requests", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("too many concurrent rustc checks".into()))]));
            }
            let _rg = StaticGuard(&RUSTC_ACTIVE);
            (200, "OK", run_rustc_sandbox_check(ctx, code))
        }
        ("POST", "/api/ab_compare") => {
            let b_mtx = match require_backend(ctx) { Ok(b) => b, Err(e) => return e };
            let brick_nm = req_j.get("brick").and_then(|v| v.as_str()).unwrap_or("").to_string();
            let prompt = req_j.get("prompt").and_then(|v| v.as_str()).unwrap_or("").to_string();
            if brick_nm.is_empty() || prompt.is_empty() {
                return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("brick and prompt are required".into()))]));
            }
            let system = req_j.get("system").and_then(|v| v.as_str()).unwrap_or("You are a concise, precise assistant.").to_string();
            let max_tok = req_j.get("max_new_tokens").and_then(|v| v.as_i64()).unwrap_or(200).clamp(8, 512);

            let mut b = lock_ok(b_mtx);
            let orig_sign = b.call(&Json::obj(vec![("op", Json::Str("list".into()))])).ok()
                .and_then(|r| {
                    if let Some(Json::Arr(arr)) = r.get("bricks") {
                        for it in arr {
                            if it.get("name").and_then(|v| v.as_str()) == Some(brick_nm.as_str()) {
                                return it.get("sign").and_then(|v| v.as_i64());
                            }
                        }
                    }
                    None
                });
            let Some(orig_sign) = orig_sign else {
                return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(format!("brick not mounted: {brick_nm}")))]));
            };

            let mut runs = Vec::new();
            let mut any_err: Option<String> = None;
            for (label, sg) in [("active_plus1", 1i64), ("dormant_zero", 0i64), ("negative_minus1", -1i64)] {
                let t_resp = b.call(&Json::obj(vec![
                    ("op", Json::Str("set_sign".into())),
                    ("name", Json::Str(brick_nm.clone())),
                    ("sign", Json::Int(sg)),
                ]));
                let toggle_ms = match t_resp {
                    Ok(ref r) if r.get("ok").and_then(|v| v.as_bool()) == Some(true) => {
                        r.get("toggle_ms").cloned().unwrap_or(Json::Float(0.0))
                    }
                    Ok(r) => { any_err = Some(format!("set_sign {sg} failed: {}", r.to_json_string())); break; }
                    Err(e) => { any_err = Some(e); break; }
                };
                let gen_r = match b.call(&Json::obj(vec![
                    ("op", Json::Str("generate".into())),
                    ("prompt", Json::Str(prompt.clone())),
                    ("system", Json::Str(system.clone())),
                    ("max_new_tokens", Json::Int(max_tok)),
                    ("temperature", Json::Float(0.0)),
                    ("force_bricks", Json::Arr(vec![Json::Str(brick_nm.clone())])),
                ])) {
                    Ok(r) if r.get("ok").and_then(|v| v.as_bool()) == Some(true) => r,
                    Ok(r) => { any_err = Some(format!("generate {label} failed: {}", r.to_json_string())); break; }
                    Err(e) => { any_err = Some(e); break; }
                };
                runs.push(Json::obj(vec![
                    ("mode", Json::Str(label.into())),
                    ("sign", Json::Int(sg)),
                    ("toggle_ms", toggle_ms),
                    ("result", gen_r),
                ]));
            }
            let restore_ok = b.call(&Json::obj(vec![
                ("op", Json::Str("set_sign".into())),
                ("name", Json::Str(brick_nm.clone())),
                ("sign", Json::Int(orig_sign)),
            ])).ok().and_then(|r| r.get("ok").and_then(|v| v.as_bool())) == Some(true);
            let snap_ok = update_snapshot_locked(ctx, &mut b).is_ok();
            if let Some(err_s) = any_err {
                return (500, "Error", Json::obj(vec![
                    ("ok", Json::Bool(false)),
                    ("error", Json::Str(err_s)),
                    ("restored", Json::Bool(restore_ok && snap_ok)),
                    ("runs", Json::Arr(runs)),
                ]));
            }
            if !restore_ok || !snap_ok {
                return (500, "Error", Json::obj(vec![
                    ("ok", Json::Bool(false)),
                    ("error", Json::Str("failed to restore original brick sign or refresh rack snapshot".into())),
                    ("restored", Json::Bool(false)),
                    ("runs", Json::Arr(runs)),
                ]));
            }
            (200, "OK", Json::obj(vec![
                ("ok", Json::Bool(true)),
                ("brick", Json::Str(brick_nm)),
                ("restored", Json::Bool(true)),
                ("restored_sign", Json::Int(orig_sign)),
                ("runs", Json::Arr(runs)),
            ]))
        }
        ("POST", "/bricks/mount") => {
            let b_mtx = match require_backend(ctx) { Ok(b) => b, Err(e) => return e };
            let raw_path = req_j.get("path").and_then(|v| v.as_str()).unwrap_or("");
            let safe_path = match validate_http_mount_path(ctx, raw_path) {
                Ok(p) => p,
                Err(e) => return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            };
            let mut pairs = vec![
                ("op", Json::Str("mount".into())),
                ("path", Json::Str(safe_path)),
            ];
            for k in ["name", "sha256", "sign", "nocache"] {
                if let Some(v) = req_j.get(k) { pairs.push((k, v.clone())); }
            }
            let mut b = lock_ok(b_mtx);
            match b.call(&Json::obj(pairs)) {
                Ok(r) => {
                    let ok = r.get("ok").and_then(|v| v.as_bool()) == Some(true);
                    if ok {
                        if let Err(e) = update_snapshot_locked(ctx, &mut b) {
                            return (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(format!("mount succeeded but rack refresh failed: {e}")))]));
                        }
                    }
                    let st = if ok { (200, "OK") } else { (400, "Bad Request") };
                    (st.0, st.1, r)
                }
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/bricks/sign") => {
            let b_mtx = match require_backend(ctx) { Ok(b) => b, Err(e) => return e };
            match req_j.get("sign") {
                Some(Json::Int(s)) if (-1..=1).contains(s) => {}
                _ => return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("sign is required and must be exact integer -1, 0, or 1".into()))])),
            }
            let mut pairs = vec![("op", Json::Str("set_sign".into()))];
            for k in ["name", "sign"] {
                if let Some(v) = req_j.get(k) { pairs.push((k, v.clone())); }
            }
            let mut b = lock_ok(b_mtx);
            match b.call(&Json::obj(pairs)) {
                Ok(r) => {
                    let ok = r.get("ok").and_then(|v| v.as_bool()) == Some(true);
                    if ok {
                        if let Err(e) = update_snapshot_locked(ctx, &mut b) {
                            return (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(format!("sign updated but rack refresh failed: {e}")))]));
                        }
                    }
                    let st = if ok { (200, "OK") } else { (400, "Bad Request") };
                    (st.0, st.1, r)
                }
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/bricks/unmount") => {
            let b_mtx = match require_backend(ctx) { Ok(b) => b, Err(e) => return e };
            let mut pairs = vec![("op", Json::Str("unmount".into()))];
            if let Some(v) = req_j.get("name") { pairs.push(("name", v.clone())); }
            let mut b = lock_ok(b_mtx);
            match b.call(&Json::obj(pairs)) {
                Ok(r) => {
                    let ok = r.get("ok").and_then(|v| v.as_bool()) == Some(true);
                    if ok { let _ = update_snapshot_locked(ctx, &mut b); }
                    let st = if ok { (200, "OK") } else { (400, "Bad Request") };
                    (st.0, st.1, r)
                }
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/generate") => {
            let b_mtx = match require_backend(ctx) { Ok(b) => b, Err(e) => return e };
            let mut pairs = vec![("op", Json::Str("generate".into()))];
            for k in ["prompt", "system", "max_new_tokens", "temperature", "force_bricks"] {
                if let Some(v) = req_j.get(k) { pairs.push((k, v.clone())); }
            }
            let mut b = lock_ok(b_mtx);
            match b.call(&Json::obj(pairs)) {
                Ok(r) => {
                    let ok = r.get("ok").and_then(|v| v.as_bool()) == Some(true);
                    if ok { let _ = update_snapshot_locked(ctx, &mut b); }
                    let st = if ok { (200, "OK") } else { (400, "Bad Request") };
                    (st.0, st.1, r)
                }
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/v1/chat/completions") => {
            let b_mtx = match require_backend(ctx) { Ok(b) => b, Err(e) => return e };
            if req_j.get("stream").and_then(|v| v.as_bool()) == Some(true) {
                return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("stream=true is not supported".into()))]));
            }
            let Some(Json::Arr(msgs)) = req_j.get("messages") else {
                return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("messages array is required".into()))]));
            };
            if msgs.is_empty() {
                return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("messages must be non-empty".into()))]));
            }
            let mut system = "You are a concise, precise assistant.".to_string();
            let mut turns: Vec<String> = Vec::new();
            for m in msgs {
                let role = m.get("role").and_then(|v| v.as_str()).unwrap_or("");
                let content = match m.get("content") {
                    Some(Json::Str(s)) => s.clone(),
                    Some(Json::Arr(parts)) => {
                        let mut acc = Vec::new();
                        for p in parts {
                            if p.get("type").and_then(|v| v.as_str()) == Some("text") {
                                if let Some(t) = p.get("text").and_then(|v| v.as_str()) {
                                    acc.push(t.to_string());
                                }
                            }
                        }
                        acc.join("\n")
                    }
                    _ => return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("each message requires string or text-parts content".into()))])),
                };
                if role == "system" { system = content; }
                else if role == "user" { turns.push(content); }
                else if role == "assistant" { turns.push(format!("[Prior Assistant]\n{content}")); }
            }
            if turns.is_empty() {
                return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str("messages must include at least one user turn".into()))]));
            }
            let prompt = turns.join("\n\n");
            let max_tok = req_j.get("max_tokens").and_then(|v| v.as_i64()).unwrap_or(256);
            let temp = req_j.get("temperature").cloned().unwrap_or(Json::Float(0.0));
            let mut gen_pairs = vec![
                ("op", Json::Str("generate".into())),
                ("system", Json::Str(system)),
                ("prompt", Json::Str(prompt)),
                ("max_new_tokens", Json::Int(max_tok)),
                ("temperature", temp),
            ];
            if let Some(fb) = req_j.get("force_bricks") { gen_pairs.push(("force_bricks", fb.clone())); }
            let mut b = lock_ok(b_mtx);
            match b.call(&Json::obj(gen_pairs)) {
                Ok(r) if r.get("ok").and_then(|v| v.as_bool()) == Some(true) => {
                    let _ = update_snapshot_locked(ctx, &mut b);
                    let text = r.get("text").and_then(|v| v.as_str()).unwrap_or("").to_string();
                    let finish_reason = r.get("finish_reason").and_then(|v| v.as_str()).unwrap_or("stop").to_string();
                    let resp = Json::obj(vec![
                        ("id", Json::Str(format!("chatcmpl-kf-{}", now_unix()))),
                        ("object", Json::Str("chat.completion".into())),
                        ("created", Json::Int(now_unix() as i64)),
                        ("model", Json::Str(ctx.anchor_cfg.model_id.clone())),
                        ("choices", Json::Arr(vec![Json::obj(vec![
                            ("index", Json::Int(0)),
                            ("message", Json::obj(vec![
                                ("role", Json::Str("assistant".into())),
                                ("content", Json::Str(text)),
                            ])),
                            ("finish_reason", Json::Str(finish_reason)),
                        ])])),
                        ("kf_meta", r),
                    ]);
                    (200, "OK", resp)
                }
                Ok(r) => (400, "Bad Request", r),
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/verify/kflo2") => {
            // Security: HTTP /verify/kflo2 only verifies server-packed live weights (never arbitrary filesystem paths)
            if req_j.get("kflo2_path").is_some() || req_j.get("input_path").is_some() {
                return (400, "Bad Request", Json::obj(vec![
                    ("ok", Json::Bool(false)),
                    ("error", Json::Str("arbitrary kflo2_path/input_path is CLI-only (`kf verify`); HTTP verifies live mounted weights only".into())),
                ]));
            }
            // Security (A7-M9): only allow mac_host matching the daemon's configured `--mac` host!
            let req_mac = req_j.get("mac_host").and_then(|v| v.as_str()).map(|s| s.trim()).filter(|s| !s.is_empty());
            let mac_opt = match req_mac {
                Some(h) => {
                    if ctx.default_mac.as_deref() != Some(h) {
                        return (403, "Forbidden", Json::obj(vec![
                            ("ok", Json::Bool(false)),
                            ("error", Json::Str("HTTP mac_host must match the daemon's configured --mac host".into())),
                        ]));
                    }
                    ctx.default_mac.as_deref()
                }
                None => {
                    // Explicit empty string `""` requests local-only; omitted defaults to configured `--mac`
                    if req_j.get("mac_host").is_some() { None } else { ctx.default_mac.as_deref() }
                }
            };
            let b_mtx = match require_backend(ctx) { Ok(b) => b, Err(e) => return e };
            let mut pairs = vec![("op", Json::Str("pack_verify".into()))];
            for k in ["layer_proj", "prompt", "system"] {
                if let Some(v) = req_j.get(k) { pairs.push((k, v.clone())); }
            }
            let pack_r = lock_ok(b_mtx).call(&Json::obj(pairs));
            let (kflo2_p, in_p, cleanup_dir, extra_proj) = match pack_r {
                Ok(pr) if pr.get("ok").and_then(|v| v.as_bool()) == Some(true) => {
                    let kp = PathBuf::from(pr.get("kflo2_path").and_then(|v| v.as_str()).unwrap_or(""));
                    let ip = PathBuf::from(pr.get("input_path").and_then(|v| v.as_str()).unwrap_or(""));
                    let cd = kp.parent().map(|p| p.to_path_buf());
                    (kp, ip, cd, pr)
                }
                Ok(pr) => return (400, "Bad Request", pr),
                Err(e) => return (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            };
            let ver = verify_cross_isa(&kflo2_p, &in_p, &ctx.kflo_dir, mac_opt);
            if let Some(cd) = cleanup_dir { let _ = fs::remove_dir_all(cd); }
            match ver {
                Ok(rep) => {
                    let mut j = report_to_json(&rep);
                    if let Json::Obj(ref mut m) = j {
                        if let Some(lp) = extra_proj.get("layer_proj") { m.insert("layer_proj".into(), lp.clone()); }
                        if let Some(xm) = extra_proj.get("x_min") { m.insert("x_min".into(), xm.clone()); }
                        if let Some(xx) = extra_proj.get("x_max") { m.insert("x_max".into(), xx.clone()); }
                        if let Some(br) = extra_proj.get("bricks") { m.insert("bricks".into(), br.clone()); }
                    }
                    (200, "OK", j)
                }
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        _ => (404, "Not Found", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(format!("unknown route {method} {path}")))])),
    }
}

fn extract_url(args: &[String]) -> String {
    for i in 0..args.len() {
        if args[i] == "--url" && i + 1 < args.len() { return args[i + 1].clone(); }
    }
    env::var("KF_URL").unwrap_or_else(|_| "http://127.0.0.1:8765".into())
}

fn cli_http(url: &str, method: &str, path: &str, body: Option<Json>) -> i32 {
    let body_s = body.map(|j| j.to_json_string());
    match http_json_call(url, method, path, body_s.as_deref()) {
        Ok((code, resp)) => {
            println!("{resp}");
            if (200..300).contains(&code) { 0 } else { 2 }
        }
        Err(e) => { eprintln!("{e}"); 2 }
    }
}

fn cmd_py_passthrough(script_name: &str, args: &[String]) -> i32 {
    let repo = find_repo_root();
    let py = default_python(&repo, None);
    let script = repo.join(script_name);
    match Command::new(&py).arg("-u").arg(&script).args(args).status() {
        Ok(st) => st.code().unwrap_or(1),
        Err(e) => { eprintln!("failed to run {script_name}: {e}"); 2 }
    }
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 2 { usage(); std::process::exit(2); }
    let sub = args[1].as_str();
    let rest = &args[2..];
    let code = match sub {
        "inspect" => cmd_inspect(rest),
        "verify" => cmd_verify(rest),
        "serve" => cmd_serve(rest),
        "list" => cli_http(&extract_url(rest), "GET", "/bricks", None),
        "mount" => {
            if rest.len() < 2 { usage(); 2 } else {
                let url = extract_url(rest);
                let mut pairs = vec![
                    ("name", Json::Str(rest[0].clone())),
                    ("path", Json::Str(rest[1].clone())),
                ];
                let mut i = 2;
                while i < rest.len() {
                    match rest[i].as_str() {
                        "--sha256" if i + 1 < rest.len() => { pairs.push(("sha256", Json::Str(rest[i + 1].clone()))); i += 2; }
                        "--sign" if i + 1 < rest.len() => {
                            let Ok(sg) = rest[i + 1].parse::<i64>() else { eprintln!("invalid --sign"); std::process::exit(2); };
                            pairs.push(("sign", Json::Int(sg)));
                            i += 2;
                        }
                        "--nocache" => { pairs.push(("nocache", Json::Bool(true))); i += 1; }
                        "--url" => { i += 2; }
                        _ => { i += 1; }
                    }
                }
                cli_http(&url, "POST", "/bricks/mount", Some(Json::obj(pairs)))
            }
        }
        "set-sign" => {
            if rest.len() < 2 { usage(); 2 } else {
                let url = extract_url(rest);
                let Ok(sign) = rest[1].parse::<i64>() else { eprintln!("invalid sign (expected -1, 0, or 1)"); std::process::exit(2); };
                cli_http(&url, "POST", "/bricks/sign", Some(Json::obj(vec![
                    ("name", Json::Str(rest[0].clone())),
                    ("sign", Json::Int(sign)),
                ])))
            }
        }
        "unmount" => {
            if rest.is_empty() { usage(); 2 } else {
                let url = extract_url(rest);
                cli_http(&url, "POST", "/bricks/unmount", Some(Json::obj(vec![
                    ("name", Json::Str(rest[0].clone())),
                ])))
            }
        }
        "generate" => {
            if rest.is_empty() { usage(); 2 } else {
                let url = extract_url(rest);
                let mut pairs = vec![("prompt", Json::Str(rest[0].clone()))];
                let mut forced: Vec<Json> = Vec::new();
                let mut i = 1;
                while i < rest.len() {
                    match rest[i].as_str() {
                        "--system" if i + 1 < rest.len() => { pairs.push(("system", Json::Str(rest[i + 1].clone()))); i += 2; }
                        "--max-tokens" if i + 1 < rest.len() => {
                            let Ok(mt) = rest[i + 1].parse::<i64>() else { eprintln!("invalid --max-tokens"); std::process::exit(2); };
                            pairs.push(("max_new_tokens", Json::Int(mt)));
                            i += 2;
                        }
                        "--temperature" if i + 1 < rest.len() => {
                            let Ok(tp) = rest[i + 1].parse::<f64>() else { eprintln!("invalid --temperature"); std::process::exit(2); };
                            pairs.push(("temperature", Json::Float(tp)));
                            i += 2;
                        }
                        "--force-brick" if i + 1 < rest.len() => { forced.push(Json::Str(rest[i + 1].clone())); i += 2; }
                        "--url" => { i += 2; }
                        _ => { i += 1; }
                    }
                }
                if !forced.is_empty() {
                    pairs.push(("force_bricks", Json::Arr(forced)));
                }
                cli_http(&url, "POST", "/generate", Some(Json::obj(pairs)))
            }
        }
        "forge" => cmd_py_passthrough("kf_brick_forge.py", rest),
        "train" => cmd_py_passthrough("rsi_v21_virgin_worker.py", rest),
        "-h" | "--help" | "help" => { usage(); 0 }
        _ => { eprintln!("unknown subcommand: {sub}"); usage(); 2 }
    };
    std::process::exit(code);
}
