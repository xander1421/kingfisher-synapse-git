//! `kf` — Pure-Rust Kingfisher Synapse-Git CLI, HTTP daemon (`kf serve`), & zero-FP KFLO v2 verifier.

use kf_rs::http_ipc::{http_json_call, read_http_request, write_http_json};
use kf_rs::json::{parse_json, Json};
use kf_rs::kflo2::{parse_and_verify, verify_cross_isa};
use kf_rs::sha256::{sha256_file, to_hex};
use kf_rs::toml_cfg::{load_kf_toml, KfConfig};
use std::env;
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::TcpListener;
use std::path::{Path, PathBuf};
use std::process::{Child, ChildStdin, ChildStdout, Command, Stdio};
use std::sync::{Arc, Mutex};
use std::thread;

struct BackendProc {
    child: Child,
    stdin: ChildStdin,
    stdout: BufReader<ChildStdout>,
}

impl Drop for BackendProc {
    fn drop(&mut self) {
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

impl BackendProc {
    fn spawn(python_bin: &str, script_path: &Path) -> Result<Self, String> {
        let mut child = Command::new(python_bin)
            .arg("-u")
            .arg(script_path)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::inherit())
            .spawn()
            .map_err(|e| format!("spawn backend ({python_bin} {}): {e}", script_path.display()))?;
        let stdin = child.stdin.take().ok_or("no backend stdin")?;
        let stdout = BufReader::new(child.stdout.take().ok_or("no backend stdout")?);
        Ok(Self { child, stdin, stdout })
    }

    fn call(&mut self, req: &Json) -> Result<Json, String> {
        let line = req.to_json_string();
        writeln!(self.stdin, "{line}").map_err(|e| format!("write backend: {e}"))?;
        self.stdin.flush().map_err(|e| format!("flush backend: {e}"))?;
        let mut resp = String::new();
        let n = self.stdout.read_line(&mut resp).map_err(|e| format!("read backend: {e}"))?;
        if n == 0 {
            return Err("backend EOF (worker exited)".into());
        }
        parse_json(resp.trim())
    }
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
    PathBuf::from("/home/alex/synapse-git")
}

fn default_python(repo: &Path, cfg_override: Option<&str>) -> String {
    if let Some(p) = cfg_override {
        if Path::new(p).exists() { return p.to_string(); }
    }
    if let Ok(p) = env::var("KF_PYTHON") {
        if Path::new(&p).exists() { return p; }
    }
    let candidates = [
        repo.join(".venv/bin/python3"),
        PathBuf::from("/home/alex/Projects/2ndme/.venv/bin/python3"),
        PathBuf::from("/Users/victorianikolenko/synapse-git/.venv/bin/python3"),
    ];
    for c in candidates {
        if c.exists() { return c.to_string_lossy().into_owned(); }
    }
    "python3".into()
}

fn usage() {
    eprintln!(
"kf — Kingfisher Synapse-Git native Rust CLI (zero-FP S283 KFLO v2 + .kfbrick runtime)

USAGE:
  kf inspect <file.kflo2 | file.kfbrick>
  kf verify <file.kflo2> <input.bin> [--kflo-dir DIR] [--mac HOST]
  kf serve [--config kf.toml] [--host 127.0.0.1] [--port 8765] [--python BIN] [--kflo-dir DIR] [--mac HOST]
  kf list [--url URL]
  kf mount <name> <path.kfbrick> [--sha256 HEX] [--sign -1|0|1] [--nocache] [--url URL]
  kf set-sign <name> <-1|0|1> [--url URL]
  kf unmount <name> [--url URL]
  kf generate <prompt> [--system MSG] [--max-tokens N] [--temperature F] [--force-brick NAME]... [--url URL]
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
    if raw.len() >= 4 && &raw[0..4] == b"KFL2" {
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
        match sha256_file(p) {
            Ok(dig) => {
                let out = Json::obj(vec![
                    ("format", Json::Str("kfbrick_or_blob".into())),
                    ("path", Json::Str(p.display().to_string())),
                    ("size_bytes", Json::Int(raw.len() as i64)),
                    ("sha256", Json::Str(to_hex(&dig))),
                ]);
                println!("{}", out.to_json_string());
                0
            }
            Err(e) => { eprintln!("hash error: {e}"); 2 }
        }
    }
}

fn report_to_json(r: &kf_rs::kflo2::CrossIsaReport) -> Json {
    let ok = r.modes_passed == r.modes_total
        && r.odd_symmetry
        && r.dormant_zero
        && r.active_both_l1 > 0
        && r.tamper_header_refused
        && r.tamper_payload_refused;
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
    ])
}

fn cmd_verify(args: &[String]) -> i32 {
    if args.len() < 2 { usage(); return 2; }
    let kflo2_path = PathBuf::from(&args[0]);
    let in_path = PathBuf::from(&args[1]);
    let repo = find_repo_root();
    let mut kflo_dir = if repo.join("s283_kflo2").exists() {
        repo.join("s283_kflo2")
    } else {
        repo.join("s283_kflo2_sync")
    };
    let mut mac_host: Option<String> = None;
    let mut i = 2;
    while i < args.len() {
        match args[i].as_str() {
            "--kflo-dir" if i + 1 < args.len() => { kflo_dir = PathBuf::from(&args[i + 1]); i += 2; }
            "--mac" if i + 1 < args.len() => { mac_host = Some(args[i + 1].clone()); i += 2; }
            _ => { i += 1; }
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

fn cmd_serve(args: &[String]) -> i32 {
    let repo = find_repo_root();
    let mut cfg_path: Option<PathBuf> = None;
    let mut host = "127.0.0.1".to_string();
    let mut port: u16 = 8765;
    let mut py_override: Option<String> = None;
    let mut kflo_dir = if repo.join("s283_kflo2").exists() {
        repo.join("s283_kflo2")
    } else {
        repo.join("s283_kflo2_sync")
    };
    let mut default_mac: Option<String> = None;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--config" | "-c" if i + 1 < args.len() => { cfg_path = Some(PathBuf::from(&args[i + 1])); i += 2; }
            "--host" if i + 1 < args.len() => { host = args[i + 1].clone(); i += 2; }
            "--port" | "-p" if i + 1 < args.len() => { port = args[i + 1].parse().unwrap_or(8765); i += 2; }
            "--python" if i + 1 < args.len() => { py_override = Some(args[i + 1].clone()); i += 2; }
            "--kflo-dir" if i + 1 < args.len() => { kflo_dir = PathBuf::from(&args[i + 1]); i += 2; }
            "--mac" if i + 1 < args.len() => { default_mac = Some(args[i + 1].clone()); i += 2; }
            _ => { i += 1; }
        }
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

    let py_bin = default_python(&repo, py_override.as_deref().or(cfg.python_bin.as_deref()));
    let backend_script = repo.join("kf_backend.py");
    let mut proc = match BackendProc::spawn(&py_bin, &backend_script) {
        Ok(p) => p,
        Err(e) => { eprintln!("{e}"); return 2; }
    };

    let init_req = Json::obj(vec![
        ("op", Json::Str("init".into())),
        ("model_id", Json::Str(cfg.model_id.clone())),
        ("model_path", Json::Str(if cfg.model_path.is_empty() { cfg.model_id.clone() } else { cfg.model_path.clone() })),
        ("device", Json::Str(cfg.device.clone())),
        ("gate_mode", Json::Str(cfg.gate_mode.clone())),
        ("window_size", Json::Int(cfg.window_size as i64)),
        ("window_stride", Json::Int(cfg.window_stride as i64)),
    ]);
    match proc.call(&init_req) {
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
        if let Some(ref s) = b.sha256 {
            pairs.push(("sha256", Json::Str(s.clone())));
        }
        match proc.call(&Json::obj(pairs)) {
            Ok(r) if r.get("ok").and_then(|v| v.as_bool()) == Some(true) => {
                eprintln!("[kf serve] mounted `{}`: {}", b.name, r.to_json_string());
            }
            Ok(r) => { eprintln!("[kf serve] REFUSING startup: mount `{}` failed: {}", b.name, r.to_json_string()); return 2; }
            Err(e) => { eprintln!("[kf serve] mount `{}` error: {e}", b.name); return 2; }
        }
    }

    let addr = format!("{host}:{port}");
    let listener = match TcpListener::bind(&addr) {
        Ok(l) => l,
        Err(e) => { eprintln!("[kf serve] bind {addr} failed: {e}"); return 2; }
    };
    eprintln!("[kf serve] listening on http://{addr}");
    let backend = Arc::new(Mutex::new(proc));
    let kflo_dir = Arc::new(kflo_dir);
    let default_mac = Arc::new(default_mac);

    for stream_res in listener.incoming() {
        let mut stream = match stream_res { Ok(s) => s, Err(_) => continue };
        let backend = Arc::clone(&backend);
        let kflo_dir = Arc::clone(&kflo_dir);
        let default_mac = Arc::clone(&default_mac);
        thread::spawn(move || {
            let req = match read_http_request(&mut stream) {
                Ok(r) => r,
                Err(_) => return,
            };
            let (status, reason, body_json) = handle_http(req.method.as_str(), req.path.as_str(), &req.body, &backend, &kflo_dir, default_mac.as_deref());
            write_http_json(&mut stream, status, reason, &body_json.to_json_string());
        });
    }
    0
}

fn handle_http(
    method: &str,
    path: &str,
    body: &str,
    backend: &Arc<Mutex<BackendProc>>,
    kflo_dir: &Path,
    default_mac: Option<&str>,
) -> (u16, &'static str, Json) {
    let parsed = if body.trim().is_empty() { Ok(Json::obj(vec![])) } else { parse_json(body) };
    let req_j = match parsed {
        Ok(j) => j,
        Err(e) => return (400, "Bad Request", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
    };

    match (method, path) {
        ("GET", "/health") => {
            let mut b = backend.lock().unwrap();
            match b.call(&Json::obj(vec![("op", Json::Str("ping".into()))])) {
                Ok(r) => (200, "OK", r),
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("GET", "/bricks") => {
            let mut b = backend.lock().unwrap();
            match b.call(&Json::obj(vec![("op", Json::Str("list".into()))])) {
                Ok(r) => (200, "OK", r),
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/bricks/mount") => {
            let mut pairs = vec![("op", Json::Str("mount".into()))];
            for k in ["name", "path", "sha256", "sign", "nocache"] {
                if let Some(v) = req_j.get(k) { pairs.push((k, v.clone())); }
            }
            let mut b = backend.lock().unwrap();
            match b.call(&Json::obj(pairs)) {
                Ok(r) => {
                    let st = if r.get("ok").and_then(|v| v.as_bool()) == Some(true) { (200, "OK") } else { (400, "Bad Request") };
                    (st.0, st.1, r)
                }
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/bricks/sign") => {
            let mut pairs = vec![("op", Json::Str("set_sign".into()))];
            for k in ["name", "sign"] {
                if let Some(v) = req_j.get(k) { pairs.push((k, v.clone())); }
            }
            let mut b = backend.lock().unwrap();
            match b.call(&Json::obj(pairs)) {
                Ok(r) => {
                    let st = if r.get("ok").and_then(|v| v.as_bool()) == Some(true) { (200, "OK") } else { (400, "Bad Request") };
                    (st.0, st.1, r)
                }
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/bricks/unmount") => {
            let mut pairs = vec![("op", Json::Str("unmount".into()))];
            if let Some(v) = req_j.get("name") { pairs.push(("name", v.clone())); }
            let mut b = backend.lock().unwrap();
            match b.call(&Json::obj(pairs)) {
                Ok(r) => (200, "OK", r),
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/generate") => {
            let mut pairs = vec![("op", Json::Str("generate".into()))];
            for k in ["prompt", "system", "max_new_tokens", "temperature", "force_bricks"] {
                if let Some(v) = req_j.get(k) { pairs.push((k, v.clone())); }
            }
            let mut b = backend.lock().unwrap();
            match b.call(&Json::obj(pairs)) {
                Ok(r) => {
                    let st = if r.get("ok").and_then(|v| v.as_bool()) == Some(true) { (200, "OK") } else { (400, "Bad Request") };
                    (st.0, st.1, r)
                }
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/v1/chat/completions") => {
            let mut system = "You are a concise, precise assistant.".to_string();
            let mut prompt = String::new();
            if let Some(Json::Arr(msgs)) = req_j.get("messages") {
                for m in msgs {
                    let role = m.get("role").and_then(|v| v.as_str()).unwrap_or("");
                    let content = m.get("content").and_then(|v| v.as_str()).unwrap_or("");
                    if role == "system" { system = content.to_string(); }
                    else if role == "user" {
                        if !prompt.is_empty() { prompt.push('\n'); }
                        prompt.push_str(content);
                    }
                }
            }
            let max_tok = req_j.get("max_tokens").and_then(|v| v.as_i64()).unwrap_or(256);
            let temp = req_j.get("temperature").cloned().unwrap_or(Json::Float(0.0));
            let mut gen_pairs = vec![
                ("op", Json::Str("generate".into())),
                ("system", Json::Str(system)),
                ("prompt", Json::Str(prompt)),
                ("max_new_tokens", Json::Int(max_tok)),
                ("temperature", temp),
            ];
            if let Some(fb) = req_j.get("force_bricks") {
                gen_pairs.push(("force_bricks", fb.clone()));
            }
            let mut b = backend.lock().unwrap();
            match b.call(&Json::obj(gen_pairs)) {
                Ok(r) => {
                    let text = r.get("text").and_then(|v| v.as_str()).unwrap_or("").to_string();
                    let resp = Json::obj(vec![
                        ("object", Json::Str("chat.completion".into())),
                        ("choices", Json::Arr(vec![Json::obj(vec![
                            ("index", Json::Int(0)),
                            ("message", Json::obj(vec![
                                ("role", Json::Str("assistant".into())),
                                ("content", Json::Str(text)),
                            ])),
                            ("finish_reason", Json::Str("stop".into())),
                        ])])),
                        ("kf_meta", r),
                    ]);
                    (200, "OK", resp)
                }
                Err(e) => (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
            }
        }
        ("POST", "/verify/kflo2") => {
            let mac = req_j.get("mac_host").and_then(|v| v.as_str()).or(default_mac);
            let (kflo2_p, in_p, cleanup_dir, extra_proj) = if let (Some(kp), Some(ip)) = (
                req_j.get("kflo2_path").and_then(|v| v.as_str()),
                req_j.get("input_path").and_then(|v| v.as_str()),
            ) {
                (PathBuf::from(kp), PathBuf::from(ip), None, None)
            } else {
                let mut pairs = vec![("op", Json::Str("pack_verify".into()))];
                for k in ["layer_proj", "prompt", "system"] {
                    if let Some(v) = req_j.get(k) { pairs.push((k, v.clone())); }
                }
                let pack_r = {
                    let mut b = backend.lock().unwrap();
                    b.call(&Json::obj(pairs))
                };
                match pack_r {
                    Ok(pr) if pr.get("ok").and_then(|v| v.as_bool()) == Some(true) => {
                        let kp = PathBuf::from(pr.get("kflo2_path").and_then(|v| v.as_str()).unwrap_or(""));
                        let ip = PathBuf::from(pr.get("input_path").and_then(|v| v.as_str()).unwrap_or(""));
                        let cd = kp.parent().map(|p| p.to_path_buf());
                        (kp, ip, cd, Some(pr))
                    }
                    Ok(pr) => return (400, "Bad Request", pr),
                    Err(e) => return (500, "Error", Json::obj(vec![("ok", Json::Bool(false)), ("error", Json::Str(e))])),
                }
            };
            let ver = verify_cross_isa(&kflo2_p, &in_p, kflo_dir, mac);
            if let Some(cd) = cleanup_dir { let _ = fs::remove_dir_all(cd); }
            match ver {
                Ok(rep) => {
                    let mut j = report_to_json(&rep);
                    if let (Json::Obj(ref mut m), Some(pr)) = (&mut j, extra_proj) {
                        if let Some(lp) = pr.get("layer_proj") { m.insert("layer_proj".into(), lp.clone()); }
                        if let Some(xm) = pr.get("x_min") { m.insert("x_min".into(), xm.clone()); }
                        if let Some(xx) = pr.get("x_max") { m.insert("x_max".into(), xx.clone()); }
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

fn cmd_train(args: &[String]) -> i32 {
    let repo = find_repo_root();
    let py = default_python(&repo, None);
    let script = repo.join("rsi_v21_virgin_worker.py");
    match Command::new(&py).arg("-u").arg(&script).args(args).status() {
        Ok(st) => st.code().unwrap_or(1),
        Err(e) => { eprintln!("failed to run train worker: {e}"); 2 }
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
                        "--sign" if i + 1 < rest.len() => { pairs.push(("sign", Json::Int(rest[i + 1].parse().unwrap_or(1)))); i += 2; }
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
                let sign: i64 = rest[1].parse().unwrap_or(99);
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
                        "--max-tokens" if i + 1 < rest.len() => { pairs.push(("max_new_tokens", Json::Int(rest[i + 1].parse().unwrap_or(256)))); i += 2; }
                        "--temperature" if i + 1 < rest.len() => { pairs.push(("temperature", Json::Float(rest[i + 1].parse().unwrap_or(0.0)))); i += 2; }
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
        "train" => cmd_train(rest),
        "-h" | "--help" | "help" => { usage(); 0 }
        _ => { eprintln!("unknown subcommand: {sub}"); usage(); 2 }
    };
    std::process::exit(code);
}
