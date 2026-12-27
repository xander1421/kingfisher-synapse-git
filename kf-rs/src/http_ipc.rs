//! Hardened pure-Rust HTTP/1.1 client & server helpers over `std::net::TcpStream`.
//! Defends against: unbounded header/line OOM, eager Content-Length allocation DoS, slowloris writes
//! (absolute per-request read deadline), cross-port localhost CSRF (strict Origin == Host),
//! chunked-body smuggling (501), DNS rebinding, and silent https:// plaintext downgrade.

use std::io::{BufReader, Read, Write};
use std::net::TcpStream;
use std::time::{Duration, Instant};

const MAX_HEADER_BYTES: u64 = 16 * 1024;
const MAX_SKIPPED_HDR_BYTES: usize = 64 * 1024;
const MAX_HEADERS: usize = 64;
const MAX_HTTP_BODY: u64 = 4 * 1024 * 1024;
const MAX_CLIENT_RESP: u64 = 16 * 1024 * 1024;
const REQ_READ_DEADLINE: Duration = Duration::from_secs(20);

#[derive(Debug)]
pub struct HttpReq {
    pub method: String,
    pub path: String,
    pub query: String,
    pub host: Option<String>,
    pub origin: Option<String>,
    pub content_type: Option<String>,
    pub body: String,
}

#[derive(Debug)]
pub struct HttpParseErr {
    pub status: u16,
    pub reason: &'static str,
    pub msg: String,
}

impl HttpParseErr {
    fn new(status: u16, reason: &'static str, msg: impl Into<String>) -> Self {
        Self { status, reason, msg: msg.into() }
    }
}

fn update_deadline(stream: &TcpStream, deadline: Instant) -> Result<(), HttpParseErr> {
    let now = Instant::now();
    if now >= deadline {
        return Err(HttpParseErr::new(408, "Request Timeout", "HTTP request read deadline exceeded"));
    }
    let rem = deadline.duration_since(now);
    let _ = stream.set_read_timeout(Some(rem));
    Ok(())
}

fn read_bounded_line(
    reader: &mut BufReader<TcpStream>,
    stream_ref: &TcpStream,
    deadline: Instant,
    max_len: usize,
) -> Result<(String, bool), HttpParseErr> {
    let mut out = Vec::new();
    let mut tmp = [0u8; 1];
    let mut truncated = false;
    loop {
        update_deadline(stream_ref, deadline)?;
        match reader.read(&mut tmp) {
            Ok(0) => break,
            Ok(_) => {
                if !truncated {
                    out.push(tmp[0]);
                    if out.len() > max_len {
                        truncated = true;
                    }
                } else if out.len() > MAX_SKIPPED_HDR_BYTES {
                    return Err(HttpParseErr::new(431, "Request Header Fields Too Large", "HTTP header line exceeds 64 KiB"));
                }
                if tmp[0] == b'\n' { break; }
            }
            Err(e) if e.kind() == std::io::ErrorKind::WouldBlock || e.kind() == std::io::ErrorKind::TimedOut => {
                return Err(HttpParseErr::new(408, "Request Timeout", "HTTP read timed out"));
            }
            Err(e) => return Err(HttpParseErr::new(400, "Bad Request", e.to_string())),
        }
    }
    if truncated {
        return Ok((String::from_utf8_lossy(&out).into_owned(), true));
    }
    let s = String::from_utf8(out).map_err(|_| HttpParseErr::new(400, "Bad Request", "non-UTF8 HTTP header"))?;
    Ok((s, false))
}

pub fn read_http_request(stream: &mut TcpStream) -> Result<HttpReq, HttpParseErr> {
    let deadline = Instant::now() + REQ_READ_DEADLINE;
    let _ = stream.set_read_timeout(Some(REQ_READ_DEADLINE));
    let _ = stream.set_write_timeout(Some(Duration::from_secs(30)));
    let clone = stream.try_clone().map_err(|e| HttpParseErr::new(500, "Internal Server Error", e.to_string()))?;
    let mut reader = BufReader::new(clone);

    let (first, first_trunc) = read_bounded_line(&mut reader, stream, deadline, 4096)?;
    if first_trunc {
        return Err(HttpParseErr::new(414, "URI Too Long", "request line exceeds 4 KiB"));
    }
    if first.is_empty() {
        return Err(HttpParseErr::new(400, "Bad Request", "empty connection"));
    }
    let mut parts = first.split_whitespace();
    let method = parts.next().unwrap_or("").to_string();
    let raw_target = parts.next().unwrap_or("/");
    let (path, query) = match raw_target.split_once('?') {
        Some((p, q)) => (p.to_string(), q.to_string()),
        None => (raw_target.to_string(), String::new()),
    };

    let mut content_len: Option<u64> = None;
    let mut host: Option<String> = None;
    let mut origin: Option<String> = None;
    let mut content_type: Option<String> = None;
    let mut expect_100 = false;
    let mut hdr_bytes: u64 = first.len() as u64;
    let mut hdr_count: usize = 0;

    loop {
        let (line, was_trunc) = read_bounded_line(&mut reader, stream, deadline, 4096)?;
        if line.is_empty() || line == "\r\n" || line == "\n" { break; }
        hdr_count += 1;
        if hdr_count > MAX_HEADERS {
            return Err(HttpParseErr::new(431, "Request Header Fields Too Large", "too many HTTP headers"));
        }
        if let Some((k, v)) = line.split_once(':') {
            let kl = k.trim().to_ascii_lowercase();
            // Skip oversized unused headers (e.g. large localhost Cookies from other apps) cleanly!
            if matches!(kl.as_str(), "cookie" | "user-agent" | "accept" | "accept-language" | "accept-encoding" | "sec-ch-ua" | "sec-ch-ua-full-version-list") {
                continue;
            }
            if was_trunc {
                return Err(HttpParseErr::new(431, "Request Header Fields Too Large", format!("header '{kl}' too long")));
            }
            hdr_bytes += line.len() as u64;
            if hdr_bytes > MAX_HEADER_BYTES {
                return Err(HttpParseErr::new(431, "Request Header Fields Too Large", "HTTP headers exceed 16 KiB limit"));
            }
            let val = v.trim();
            if kl == "transfer-encoding" {
                return Err(HttpParseErr::new(501, "Not Implemented", "Transfer-Encoding (chunked) is not supported; send explicit Content-Length"));
            } else if kl == "content-length" {
                if content_len.is_some() {
                    return Err(HttpParseErr::new(400, "Bad Request", "duplicate Content-Length header"));
                }
                let n = val.parse::<u64>().map_err(|_| HttpParseErr::new(400, "Bad Request", "invalid Content-Length"))?;
                if n > MAX_HTTP_BODY {
                    return Err(HttpParseErr::new(413, "Payload Too Large", format!("request body too large ({n} > {MAX_HTTP_BODY})")));
                }
                content_len = Some(n);
            } else if kl == "host" {
                host = Some(val.to_string());
            } else if kl == "origin" {
                origin = Some(val.to_string());
            } else if kl == "content-type" {
                content_type = Some(val.to_string());
            } else if kl == "expect" && val.eq_ignore_ascii_case("100-continue") {
                expect_100 = true;
            }
        }
    }

    if matches!(method.as_str(), "POST" | "PUT" | "PATCH") && content_len.is_none() {
        return Err(HttpParseErr::new(411, "Length Required", "POST/PUT/PATCH requests require explicit Content-Length"));
    }

    let len = content_len.unwrap_or(0);
    if expect_100 && len > 0 {
        let _ = stream.write_all(b"HTTP/1.1 100 Continue\r\n\r\n");
        let _ = stream.flush();
    }

    let mut buf = Vec::new();
    if len > 0 {
        let mut remaining = len as usize;
        let mut chunk = [0u8; 4096];
        while remaining > 0 {
            update_deadline(stream, deadline)?;
            let want = remaining.min(chunk.len());
            match reader.read(&mut chunk[..want]) {
                Ok(0) => break,
                Ok(n) => {
                    buf.extend_from_slice(&chunk[..n]);
                    remaining -= n;
                }
                Err(e) if e.kind() == std::io::ErrorKind::WouldBlock || e.kind() == std::io::ErrorKind::TimedOut => {
                    return Err(HttpParseErr::new(408, "Request Timeout", "HTTP body read timed out"));
                }
                Err(e) => return Err(HttpParseErr::new(400, "Bad Request", e.to_string())),
            }
        }
        if (buf.len() as u64) != len {
            return Err(HttpParseErr::new(400, "Bad Request", "truncated HTTP request body"));
        }
    }
    Ok(HttpReq { method, path, query, host, origin, content_type, body: String::from_utf8_lossy(&buf).into_owned() })
}

fn is_loopback_authority(authority: &str) -> bool {
    let a = authority.trim();
    if let Some(rest) = a.strip_prefix('[') {
        let Some((host, tail)) = rest.split_once(']') else { return false; };
        let port_ok = tail.is_empty()
            || tail.strip_prefix(':').is_some_and(|p| !p.is_empty() && p.bytes().all(|b| b.is_ascii_digit()));
        return host == "::1" && port_ok;
    }
    let (host, port_ok) = match a.split_once(':') {
        Some((h, p)) => (h, !p.is_empty() && p.bytes().all(|b| b.is_ascii_digit())),
        None => (a, true),
    };
    port_ok && matches!(host, "127.0.0.1" | "localhost")
}

fn origin_authority(orig: &str) -> Option<&str> {
    let rest = orig.strip_prefix("http://").or_else(|| orig.strip_prefix("https://"))?;
    if rest.contains('@') || rest.contains(' ') { return None; }
    let auth = rest.split('/').next()?;
    if auth.is_empty() { None } else { Some(auth) }
}

/// Strict same-origin & loopback check:
/// 1. When `!allow_remote`, Host must be a loopback authority (`127.0.0.1`, `localhost`, `[::1]`).
/// 2. Whenever `Origin` is present (even with `--allow-remote`), its authority MUST match `Host`
///    exactly (closing cross-port localhost CSRF from another local port!) AND use `http://` on loopback.
/// 3. Mutating browser requests (`Origin` present + `POST`/`PUT`/`PATCH`) require `application/json`.
pub fn check_origin_and_host(req: &HttpReq, allow_remote: bool) -> bool {
    if !allow_remote {
        if let Some(h) = req.host.as_deref() {
            if !is_loopback_authority(h) { return false; }
        }
    }
    if let Some(orig) = req.origin.as_deref() {
        let Some(auth) = origin_authority(orig) else { return false; };
        if !allow_remote {
            if !orig.starts_with("http://") || !is_loopback_authority(auth) {
                return false;
            }
        }
        match req.host.as_deref() {
            Some(h) if auth.eq_ignore_ascii_case(h.trim()) => {}
            _ => return false,
        }
        if matches!(req.method.as_str(), "POST" | "PUT" | "PATCH") {
            let ct = req.content_type.as_deref().unwrap_or("");
            if !ct.to_ascii_lowercase().starts_with("application/json") {
                return false;
            }
        }
    }
    true
}

pub fn is_loopback_origin_and_host(req: &HttpReq) -> bool {
    check_origin_and_host(req, false)
}

pub fn write_http_bytes(stream: &mut TcpStream, status: u16, reason: &str, content_type: &str, body: &[u8]) {
    let _ = stream.set_write_timeout(Some(Duration::from_secs(30)));
    let hdr = format!(
        "HTTP/1.1 {status} {reason}\r\n\
         Content-Type: {content_type}\r\n\
         Content-Length: {}\r\n\
         X-Content-Type-Options: nosniff\r\n\
         X-Frame-Options: DENY\r\n\
         Referrer-Policy: no-referrer\r\n\
         Content-Security-Policy: default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'\r\n\
         Connection: close\r\n\r\n",
        body.len()
    );
    let _ = stream.write_all(hdr.as_bytes());
    let _ = stream.write_all(body);
    let _ = stream.flush();
}

pub fn write_http_head(stream: &mut TcpStream, status: u16, reason: &str, content_type: &str, content_len: usize) {
    let _ = stream.set_write_timeout(Some(Duration::from_secs(30)));
    let hdr = format!(
        "HTTP/1.1 {status} {reason}\r\n\
         Content-Type: {content_type}\r\n\
         Content-Length: {content_len}\r\n\
         X-Content-Type-Options: nosniff\r\n\
         X-Frame-Options: DENY\r\n\
         Referrer-Policy: no-referrer\r\n\
         Connection: close\r\n\r\n"
    );
    let _ = stream.write_all(hdr.as_bytes());
    let _ = stream.flush();
}

pub fn write_http_json(stream: &mut TcpStream, status: u16, reason: &str, json_body: &str) {
    write_http_bytes(stream, status, reason, "application/json; charset=utf-8", json_body.as_bytes());
}

pub fn write_http_empty(stream: &mut TcpStream, status: u16, reason: &str) {
    write_http_bytes(stream, status, reason, "text/plain; charset=utf-8", b"");
}

pub fn http_json_call(base_url: &str, method: &str, path: &str, body: Option<&str>) -> Result<(u16, String), String> {
    if base_url.starts_with("https://") {
        return Err("https:// is not supported by pure-std http_ipc; use http://127.0.0.1 or an SSH tunnel".into());
    }
    if base_url.contains('\r') || base_url.contains('\n') || path.contains('\r') || path.contains('\n') {
        return Err("CRLF injection rejected in URL/path".into());
    }
    let addr = base_url
        .trim_start_matches("http://")
        .trim_end_matches('/');
    let mut stream = TcpStream::connect(addr).map_err(|e| format!("connect {addr}: {e} (is `kf serve` running?)"))?;
    let _ = stream.set_read_timeout(Some(Duration::from_secs(185)));
    let _ = stream.set_write_timeout(Some(Duration::from_secs(15)));
    let payload = body.unwrap_or("");
    let req = format!(
        "{method} {path} HTTP/1.1\r\nHost: {addr}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{payload}",
        payload.len()
    );
    stream.write_all(req.as_bytes()).map_err(|e| e.to_string())?;
    stream.flush().map_err(|e| e.to_string())?;

    let mut raw_bytes = Vec::new();
    stream.take(MAX_CLIENT_RESP).read_to_end(&mut raw_bytes).map_err(|e| e.to_string())?;
    let raw = String::from_utf8_lossy(&raw_bytes);
    let (hdr, resp_body) = raw.split_once("\r\n\r\n").or_else(|| raw.split_once("\n\n")).unwrap_or((&raw, ""));
    let code = hdr.lines().next().and_then(|l| l.split_whitespace().nth(1)).and_then(|s| s.parse().ok()).unwrap_or(500);
    Ok((code, resp_body.to_string()))
}
