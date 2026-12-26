//! Hardened pure-Rust HTTP/1.1 client & server helpers over `std::net::TcpStream`.
//! Defends against: unbounded header/line OOM, eager Content-Length allocation DoS, slowloris writes,
//! wildcard CORS CSRF, DNS rebinding, and silent https:// plaintext downgrade.

use std::io::{BufReader, Read, Write};
use std::net::TcpStream;
use std::time::Duration;

const MAX_HEADER_BYTES: u64 = 16 * 1024;
const MAX_HEADERS: usize = 64;
const MAX_HTTP_BODY: u64 = 4 * 1024 * 1024;
const MAX_CLIENT_RESP: u64 = 16 * 1024 * 1024;

#[derive(Debug)]
pub struct HttpReq {
    pub method: String,
    pub path: String,
    pub query: String,
    pub host: Option<String>,
    pub origin: Option<String>,
    pub body: String,
}

fn read_bounded_line(reader: &mut BufReader<TcpStream>, max_len: usize) -> Result<String, String> {
    let mut out = Vec::new();
    let mut tmp = [0u8; 1];
    loop {
        match reader.read(&mut tmp) {
            Ok(0) => break,
            Ok(_) => {
                out.push(tmp[0]);
                if tmp[0] == b'\n' { break; }
                if out.len() > max_len { return Err("HTTP header line too long".into()); }
            }
            Err(e) => return Err(e.to_string()),
        }
    }
    String::from_utf8(out).map_err(|_| "non-UTF8 HTTP header".into())
}

pub fn read_http_request(stream: &mut TcpStream) -> Result<HttpReq, String> {
    let _ = stream.set_read_timeout(Some(Duration::from_secs(20)));
    let _ = stream.set_write_timeout(Some(Duration::from_secs(30)));
    let mut reader = BufReader::new(stream.try_clone().map_err(|e| e.to_string())?);

    let first = read_bounded_line(&mut reader, 4096)?;
    if first.is_empty() { return Err("empty connection".into()); }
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
    let mut hdr_bytes: u64 = first.len() as u64;
    let mut hdr_count: usize = 0;

    loop {
        let line = read_bounded_line(&mut reader, 4096)?;
        hdr_bytes += line.len() as u64;
        if hdr_bytes > MAX_HEADER_BYTES { return Err("HTTP headers exceed 16 KiB limit".into()); }
        if line.is_empty() || line == "\r\n" || line == "\n" { break; }
        hdr_count += 1;
        if hdr_count > MAX_HEADERS { return Err("too many HTTP headers".into()); }
        if let Some((k, v)) = line.split_once(':') {
            let kl = k.trim().to_ascii_lowercase();
            let val = v.trim();
            if kl == "content-length" {
                if content_len.is_some() { return Err("duplicate Content-Length header".into()); }
                let n = val.parse::<u64>().map_err(|_| "invalid Content-Length".to_string())?;
                if n > MAX_HTTP_BODY { return Err(format!("request body too large ({n} > {MAX_HTTP_BODY})")); }
                content_len = Some(n);
            } else if kl == "host" {
                host = Some(val.to_string());
            } else if kl == "origin" {
                origin = Some(val.to_string());
            }
        }
    }

    let len = content_len.unwrap_or(0);
    // Incremental bounded read — never pre-allocates MAX_HTTP_BODY before bytes actually arrive
    let mut buf = Vec::new();
    if len > 0 {
        let mut limited = reader.take(len);
        limited.read_to_end(&mut buf).map_err(|e| e.to_string())?;
        if (buf.len() as u64) != len {
            return Err("truncated HTTP request body".into());
        }
    }
    Ok(HttpReq { method, path, query, host, origin, body: String::from_utf8_lossy(&buf).into_owned() })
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

pub fn is_loopback_origin_and_host(req: &HttpReq) -> bool {
    let host_ok = match req.host.as_deref() {
        None => true,
        Some(h) => is_loopback_authority(h),
    };
    let origin_ok = match req.origin.as_deref() {
        None => true,
        Some(orig) => {
            if let Some(rest) = orig.strip_prefix("http://") {
                let auth = rest.split('/').next().unwrap_or("");
                is_loopback_authority(auth)
            } else {
                false
            }
        }
    };
    host_ok && origin_ok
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
    let _ = stream.set_read_timeout(Some(Duration::from_secs(120)));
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
