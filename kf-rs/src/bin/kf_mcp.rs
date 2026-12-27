//! `kf-mcp` — Pure-Rust non-blocking stdio MCP server (JSON-RPC 2.0, MCP 2024-11-05).
//!
//! Strictly exposes 5 fast tools (Guardrail #3 — NO `train` tool):
//!   1. `kf_list`         — list anchor & mounted `.kfbrick` modules
//!   2. `kf_mount`        — hot-mount a `.kfbrick` (within repo bricks/ or v21_bricks/)
//!   3. `kf_set_sign`     — sub-ms hot sign toggle (+1 active / 0 dormant / -1 negative memory)
//!   4. `kf_generate`     — single-pass neural-gated generation through active bricks
//!   5. `kf_verify_kflo2` — zero-float S283 KFLO v2 determinism & tamper check
//!
//! Tool calls execute on background worker threads so `ping` / `tools/list` never block behind
//! long-running generation calls, and invalid UTF-8 / malformed JSON returns exact JSON-RPC errors.

use kf_rs::http_ipc::http_json_call;
use kf_rs::json::{parse_json, Json};
use kf_rs::kflo2::verify_cross_isa;
use std::env;
use std::io::{self, BufRead, Write};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::thread;

const MAX_MCP_LINE: usize = 8 * 1024 * 1024;

fn kf_url() -> String {
    env::var("KF_URL").unwrap_or_else(|_| "http://127.0.0.1:8765".into())
}

fn kflo_dir() -> PathBuf {
    if let Ok(d) = env::var("KF_KFLO_DIR") { return PathBuf::from(d); }
    if let Ok(exe) = env::current_exe() {
        for anc in exe.ancestors() {
            if anc.join("s283_kflo2").exists() { return anc.join("s283_kflo2"); }
            if anc.join("s283_kflo2_sync").exists() { return anc.join("s283_kflo2_sync"); }
        }
    }
    PathBuf::from("s283_kflo2")
}

fn tool_schema(name: &str, desc: &str, props: Vec<(&str, Json)>, required: Vec<&str>) -> Json {
    Json::obj(vec![
        ("name", Json::Str(name.into())),
        ("description", Json::Str(desc.into())),
        ("inputSchema", Json::obj(vec![
            ("type", Json::Str("object".into())),
            ("properties", Json::obj(props)),
            ("required", Json::Arr(required.into_iter().map(|s| Json::Str(s.into())).collect())),
        ])),
    ])
}

fn prop(ty: &str, desc: &str) -> Json {
    Json::obj(vec![("type", Json::Str(ty.into())), ("description", Json::Str(desc.into()))])
}

fn sign_prop(desc: &str) -> Json {
    Json::obj(vec![
        ("type", Json::Str("integer".into())),
        ("enum", Json::Arr(vec![Json::Int(-1), Json::Int(0), Json::Int(1)])),
        ("description", Json::Str(desc.into())),
    ])
}

fn tools_list_result() -> Json {
    Json::obj(vec![("tools", Json::Arr(vec![
        tool_schema(
            "kf_list",
            "List frozen anchor metadata and all mounted .kfbrick modules (SHA-256, sign, rank, keys, last L18 margin).",
            vec![],
            vec![],
        ),
        tool_schema(
            "kf_mount",
            "Hot-mount a .kfbrick module inside repo bricks/ or v21_bricks/ with optional SHA-256 verification and sign (+1/0/-1).",
            vec![
                ("name", prop("string", "Unique mount name (e.g. rust_borrow)")),
                ("path", prop("string", "Path to .kfbrick file inside repo bricks/ or v21_bricks/")),
                ("sha256", prop("string", "Optional expected SHA-256 hex digest")),
                ("sign", sign_prop("Initial sign: 1 (active), 0 (dormant), -1 (negative memory)")),
            ],
            vec!["name", "path"],
        ),
        tool_schema(
            "kf_set_sign",
            "Hot-toggle a mounted brick's sign in sub-millisecond time without touching base weights: +1 active, 0 dormant, -1 negative memory.",
            vec![
                ("name", prop("string", "Mounted brick name")),
                ("sign", sign_prop("New sign: 1, 0, or -1")),
            ],
            vec!["name", "sign"],
        ),
        tool_schema(
            "kf_generate",
            "Run single-pass neural-gated generation through the frozen anchor and currently mounted bricks.",
            vec![
                ("prompt", prop("string", "User prompt text")),
                ("system", prop("string", "Optional system instruction")),
                ("max_new_tokens", prop("integer", "Maximum tokens to generate (default 256, max 2048)")),
                ("temperature", prop("number", "Sampling temperature (0.0 = greedy deterministic)")),
                ("force_bricks", Json::obj(vec![
                    ("type", Json::Str("array".into())),
                    ("items", Json::obj(vec![("type", Json::Str("string".into()))])),
                    ("description", Json::Str("Optional list of mounted brick names (or [\"*\"]) to force-activate regardless of L18 gate margin.".into())),
                ])),
            ],
            vec!["prompt"],
        ),
        tool_schema(
            "kf_verify_kflo2",
            "Run zero-float S283 KFLO v2 cross-ISA determinism (memcmp == 0) + odd-symmetry + header/payload tamper verification.",
            vec![
                ("kflo2_path", prop("string", "Optional .kflo2 file path (omit to pack live mounted bricks from kf serve)")),
                ("input_path", prop("string", "Optional .in.bin input file path (used with kflo2_path)")),
                ("layer_proj", prop("string", "Optional layer projection key when verifying live bricks (default L35_down_proj)")),
                ("prompt", prop("string", "Optional prompt for capturing real live activations")),
                ("system", prop("string", "Optional system prompt matching the brick training template")),
                ("mac_host", prop("string", "Optional SSH host (must match daemon --mac when verifying via HTTP)")),
            ],
            vec![],
        ),
    ]))])
}

fn call_tool(name: &str, args: &Json) -> Result<(String, bool), (i64, String)> {
    let url = kf_url();
    match name {
        "kf_list" => Ok(match http_json_call(&url, "GET", "/bricks", None) {
            Ok((c, body)) => (body, !(200..300).contains(&c)),
            Err(e) => (e, true),
        }),
        "kf_mount" => Ok(match http_json_call(&url, "POST", "/bricks/mount", Some(&args.to_json_string())) {
            Ok((c, body)) => (body, !(200..300).contains(&c)),
            Err(e) => (e, true),
        }),
        "kf_set_sign" => {
            match args.get("sign") {
                Some(Json::Int(s)) if (-1..=1).contains(s) => {}
                _ => return Ok(("sign is required and must be exact integer -1, 0, or 1".into(), true)),
            }
            Ok(match http_json_call(&url, "POST", "/bricks/sign", Some(&args.to_json_string())) {
                Ok((c, body)) => (body, !(200..300).contains(&c)),
                Err(e) => (e, true),
            })
        }
        "kf_generate" => Ok(match http_json_call(&url, "POST", "/generate", Some(&args.to_json_string())) {
            Ok((c, body)) => (body, !(200..300).contains(&c)),
            Err(e) => (e, true),
        }),
        "kf_verify_kflo2" => {
            if let (Some(kp), Some(ip)) = (
                args.get("kflo2_path").and_then(|v| v.as_str()),
                args.get("input_path").and_then(|v| v.as_str()),
            ) {
                let mac_req = args.get("mac_host").and_then(|v| v.as_str()).map(|s| s.trim()).filter(|s| !s.is_empty());
                if let Some(h) = mac_req {
                    match env::var("KF_MAC_HOST").ok().map(|s| s.trim().to_string()).filter(|s| !s.is_empty()) {
                        Some(allowed) if allowed == h => {}
                        _ => return Ok(("mac_host is restricted to configured KF_MAC_HOST env var".into(), true)),
                    }
                }
                Ok(match verify_cross_isa(Path::new(kp), Path::new(ip), &kflo_dir(), mac_req) {
                    Ok(r) => {
                        let ok = r.modes_passed == r.modes_total
                            && r.odd_symmetry
                            && r.dormant_zero
                            && r.active_both_l1 > 0
                            && r.platforms.len() >= 2
                            && r.tamper_header_refused
                            && r.tamper_payload_refused;
                        let out = Json::obj(vec![
                            ("ok", Json::Bool(ok)),
                            ("modes_passed", Json::Int(r.modes_passed as i64)),
                            ("modes_total", Json::Int(r.modes_total as i64)),
                            ("odd_symmetry", Json::Bool(r.odd_symmetry)),
                            ("dormant_zero", Json::Bool(r.dormant_zero)),
                            ("active_non_zero", Json::Bool(r.active_both_l1 > 0)),
                            ("tamper_header_refused", Json::Bool(r.tamper_header_refused)),
                            ("tamper_payload_refused", Json::Bool(r.tamper_payload_refused)),
                            ("qx", Json::Int(r.qx as i64)),
                            ("active_both_sha256", Json::Str(r.active_both_sha)),
                            ("active_both_l1", Json::Str(r.active_both_l1.to_string())),
                            ("platforms", Json::Arr(r.platforms.into_iter().map(Json::Str).collect())),
                        ]);
                        (out.to_json_string(), !ok)
                    }
                    Err(e) => (e, true),
                })
            } else {
                Ok(match http_json_call(&url, "POST", "/verify/kflo2", Some(&args.to_json_string())) {
                    Ok((c, body)) => (body, !(200..300).contains(&c)),
                    Err(e) => (e, true),
                })
            }
        }
        other => Err((-32602, format!("unknown tool: {other}"))),
    }
}

fn rpc_ok(id: Json, result: Json) -> Json {
    Json::obj(vec![("jsonrpc", Json::Str("2.0".into())), ("id", id), ("result", result)])
}

fn rpc_err(id: Json, code: i64, msg: &str) -> Json {
    Json::obj(vec![
        ("jsonrpc", Json::Str("2.0".into())),
        ("id", id),
        ("error", Json::obj(vec![("code", Json::Int(code)), ("message", Json::Str(msg.into()))])),
    ])
}

fn send_reply(out_mtx: &Mutex<io::Stdout>, reply: &Json) {
    if let Ok(mut out) = out_mtx.lock() {
        let _ = writeln!(out, "{}", reply.to_json_string());
        let _ = out.flush();
    }
}

fn main() {
    let stdin = io::stdin();
    let mut reader = stdin.lock();
    let out_mtx = Arc::new(Mutex::new(io::stdout()));
    let mut workers: Vec<thread::JoinHandle<()>> = Vec::new();
    let mut raw = Vec::new();

    loop {
        raw.clear();
        let n = match reader.read_until(b'\n', &mut raw) {
            Ok(0) => break,
            Ok(n) => n,
            Err(_) => break,
        };
        if n > MAX_MCP_LINE {
            send_reply(&out_mtx, &rpc_err(Json::Null, -32700, "frame exceeds 8 MiB limit"));
            continue;
        }
        let line = match std::str::from_utf8(&raw) {
            Ok(s) => s.trim(),
            Err(_) => {
                send_reply(&out_mtx, &rpc_err(Json::Null, -32700, "invalid UTF-8 in JSON-RPC frame"));
                continue;
            }
        };
        if line.is_empty() { continue; }
        let msg = match parse_json(line) {
            Ok(v) => v,
            Err(e) => {
                send_reply(&out_mtx, &rpc_err(Json::Null, -32700, &format!("parse error: {e}")));
                continue;
            }
        };
        let Json::Obj(_) = msg else {
            send_reply(&out_mtx, &rpc_err(Json::Null, -32600, "invalid request: expected JSON-RPC object (batches unsupported)"));
            continue;
        };
        let id = msg.get("id").cloned();
        let method_opt = msg.get("method").and_then(|v| v.as_str()).map(|s| s.to_string());
        let Some(method) = method_opt else {
            send_reply(&out_mtx, &rpc_err(id.unwrap_or(Json::Null), -32600, "invalid request: missing string method"));
            continue;
        };
        let Some(id) = id else {
            // Notification (e.g. notifications/initialized) — no reply per JSON-RPC 2.0
            continue;
        };

        match method.as_str() {
            "initialize" => send_reply(&out_mtx, &rpc_ok(id, Json::obj(vec![
                ("protocolVersion", Json::Str("2024-11-05".into())),
                ("capabilities", Json::obj(vec![("tools", Json::obj(vec![]))])),
                ("serverInfo", Json::obj(vec![
                    ("name", Json::Str("kf-mcp".into())),
                    ("version", Json::Str("0.1.0".into())),
                ])),
            ]))),
            "ping" => send_reply(&out_mtx, &rpc_ok(id, Json::obj(vec![]))),
            "tools/list" => send_reply(&out_mtx, &rpc_ok(id, tools_list_result())),
            "tools/call" => {
                let params = msg.get("params").cloned().unwrap_or(Json::obj(vec![]));
                let tname = params.get("name").and_then(|v| v.as_str()).unwrap_or("").to_string();
                let targs = params.get("arguments").cloned().unwrap_or(Json::obj(vec![]));
                let out_bg = Arc::clone(&out_mtx);
                workers.retain(|h| !h.is_finished());
                workers.push(thread::spawn(move || {
                    let reply = match call_tool(&tname, &targs) {
                        Ok((text, is_err)) => rpc_ok(id, Json::obj(vec![
                            ("content", Json::Arr(vec![Json::obj(vec![
                                ("type", Json::Str("text".into())),
                                ("text", Json::Str(text)),
                            ])])),
                            ("isError", Json::Bool(is_err)),
                        ])),
                        Err((code, emsg)) => rpc_err(id, code, &emsg),
                    };
                    send_reply(&out_bg, &reply);
                }));
            }
            _ => send_reply(&out_mtx, &rpc_err(id, -32601, &format!("method not found: {method}"))),
        }
    }
    for h in workers { let _ = h.join(); }
}
