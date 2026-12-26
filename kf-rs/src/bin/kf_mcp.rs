//! `kf-mcp` — Pure-Rust non-blocking stdio MCP server (JSON-RPC 2.0, MCP 2024-11-05).
//!
//! Strictly exposes 5 fast non-blocking tools (Guardrail #3 — NO `train` tool):
//!   1. `kf_list`         — list anchor & mounted `.kfbrick` modules
//!   2. `kf_mount`        — hot-mount a `.kfbrick` with optional SHA-256 verify & sign
//!   3. `kf_set_sign`     — ~1 ms hot sign toggle (+1 active / 0 dormant / -1 negative memory)
//!   4. `kf_generate`     — single-pass neural-gated generation through active bricks
//!   5. `kf_verify_kflo2` — zero-float S283 KFLO v2 determinism & tamper check

use kf_rs::http_ipc::http_json_call;
use kf_rs::json::{parse_json, Json};
use kf_rs::kflo2::verify_cross_isa;
use std::env;
use std::io::{self, BufRead, Write};
use std::path::{Path, PathBuf};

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
            "Hot-mount a .kfbrick module from NVMe/RAM into the live router with optional SHA-256 verification and sign (+1/0/-1).",
            vec![
                ("name", prop("string", "Unique mount name (e.g. rust_borrow)")),
                ("path", prop("string", "Absolute path to .kfbrick file")),
                ("sha256", prop("string", "Optional expected SHA-256 hex digest")),
                ("sign", prop("integer", "Initial sign: 1 (active), 0 (dormant), -1 (negative memory)")),
            ],
            vec!["name", "path"],
        ),
        tool_schema(
            "kf_set_sign",
            "Hot-toggle a mounted brick's sign in ~1 ms without touching base weights: +1 active, 0 dormant, -1 negative memory.",
            vec![
                ("name", prop("string", "Mounted brick name")),
                ("sign", prop("integer", "New sign: 1, 0, or -1")),
            ],
            vec!["name", "sign"],
        ),
        tool_schema(
            "kf_generate",
            "Run single-pass neural-gated generation through the frozen anchor and currently mounted bricks. Pass optional force_bricks (e.g. [\"domain_a_linux\"] or [\"*\"]) to bypass the L18 gate when the caller already knows the domain.",
            vec![
                ("prompt", prop("string", "User prompt text")),
                ("system", prop("string", "Optional system instruction")),
                ("max_new_tokens", prop("integer", "Maximum tokens to generate (default 256, max 2048)")),
                ("temperature", prop("number", "Sampling temperature (0.0 = greedy deterministic)")),
                ("force_bricks", Json::obj(vec![
                    ("type", Json::Str("array".into())),
                    ("items", Json::obj(vec![("type", Json::Str("string".into()))])),
                    ("description", Json::Str("Optional list of mounted brick names (or [\"*\"]) to force-activate regardless of L18 gate margin (still respects sign==0 and reports real margins).".into())),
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
                ("mac_host", prop("string", "Optional SSH host for Mac ARM64 cross-ISA check")),
            ],
            vec![],
        ),
    ]))])
}

fn call_tool(name: &str, args: &Json) -> (String, bool) {
    let url = kf_url();
    match name {
        "kf_list" => match http_json_call(&url, "GET", "/bricks", None) {
            Ok((c, body)) => (body, !(200..300).contains(&c)),
            Err(e) => (e, true),
        },
        "kf_mount" => match http_json_call(&url, "POST", "/bricks/mount", Some(&args.to_json_string())) {
            Ok((c, body)) => (body, !(200..300).contains(&c)),
            Err(e) => (e, true),
        },
        "kf_set_sign" => match http_json_call(&url, "POST", "/bricks/sign", Some(&args.to_json_string())) {
            Ok((c, body)) => (body, !(200..300).contains(&c)),
            Err(e) => (e, true),
        },
        "kf_generate" => match http_json_call(&url, "POST", "/generate", Some(&args.to_json_string())) {
            Ok((c, body)) => (body, !(200..300).contains(&c)),
            Err(e) => (e, true),
        },
        "kf_verify_kflo2" => {
            if let (Some(kp), Some(ip)) = (
                args.get("kflo2_path").and_then(|v| v.as_str()),
                args.get("input_path").and_then(|v| v.as_str()),
            ) {
                let mac = args.get("mac_host").and_then(|v| v.as_str());
                match verify_cross_isa(Path::new(kp), Path::new(ip), &kflo_dir(), mac) {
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
                }
            } else {
                match http_json_call(&url, "POST", "/verify/kflo2", Some(&args.to_json_string())) {
                    Ok((c, body)) => (body, !(200..300).contains(&c)),
                    Err(e) => (e, true),
                }
            }
        }
        other => (format!("unknown tool: {other}"), true),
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

fn main() {
    let stdin = io::stdin();
    let mut stdout = io::stdout();
    for line_res in stdin.lock().lines() {
        let line = match line_res { Ok(l) => l, Err(_) => break };
        let trimmed = line.trim();
        if trimmed.is_empty() { continue; }
        let msg = match parse_json(trimmed) {
            Ok(v) => v,
            Err(e) => {
                let _ = writeln!(stdout, "{}", rpc_err(Json::Null, -32700, &format!("parse error: {e}")).to_json_string());
                let _ = stdout.flush();
                continue;
            }
        };
        let method = msg.get("method").and_then(|v| v.as_str()).unwrap_or("");
        let id = msg.get("id").cloned();
        if id.is_none() {
            // Notification (e.g. notifications/initialized) — no reply per JSON-RPC 2.0
            continue;
        }
        let id = id.unwrap();
        let reply = match method {
            "initialize" => rpc_ok(id, Json::obj(vec![
                ("protocolVersion", Json::Str("2024-11-05".into())),
                ("capabilities", Json::obj(vec![("tools", Json::obj(vec![]))])),
                ("serverInfo", Json::obj(vec![
                    ("name", Json::Str("kf-mcp".into())),
                    ("version", Json::Str("0.1.0".into())),
                ])),
            ])),
            "ping" => rpc_ok(id, Json::obj(vec![])),
            "tools/list" => rpc_ok(id, tools_list_result()),
            "tools/call" => {
                let params = msg.get("params").cloned().unwrap_or(Json::obj(vec![]));
                let tname = params.get("name").and_then(|v| v.as_str()).unwrap_or("");
                let targs = params.get("arguments").cloned().unwrap_or(Json::obj(vec![]));
                let (text, is_err) = call_tool(tname, &targs);
                rpc_ok(id, Json::obj(vec![
                    ("content", Json::Arr(vec![Json::obj(vec![
                        ("type", Json::Str("text".into())),
                        ("text", Json::Str(text)),
                    ])])),
                    ("isError", Json::Bool(is_err)),
                ]))
            }
            _ => rpc_err(id, -32601, &format!("method not found: {method}")),
        };
        if writeln!(stdout, "{}", reply.to_json_string()).is_err() { break; }
        let _ = stdout.flush();
    }
}
