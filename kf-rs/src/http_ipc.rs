//! Minimal pure-Rust HTTP/1.1 client & request/response helpers over `std::net::TcpStream`.

use std::io::{BufRead, BufReader, Read, Write};
use std::net::TcpStream;
use std::time::Duration;

#[derive(Debug)]
pub struct HttpReq {
    pub method: String,
    pub path: String,
    pub body: String,
}

pub fn read_http_request(stream: &mut TcpStream) -> Result<HttpReq, String> {
    let mut reader = BufReader::new(stream.try_clone().map_err(|e| e.to_string())?);
    let mut first = String::new();
    let n = reader.read_line(&mut first).map_err(|e| e.to_string())?;
    if n == 0 { return Err("empty connection".into()); }
    let mut parts = first.split_whitespace();
    let method = parts.next().unwrap_or("").to_string();
    let path = parts.next().unwrap_or("/").to_string();
    let mut content_len: usize = 0;
    loop {
        let mut line = String::new();
        let m = reader.read_line(&mut line).map_err(|e| e.to_string())?;
        if m == 0 || line == "\r\n" || line == "\n" { break; }
        if let Some((k, v)) = line.split_once(':') {
            if k.trim().eq_ignore_ascii_case("content-length") {
                content_len = v.trim().parse().unwrap_or(0);
            }
        }
    }
    let mut buf = vec![0u8; content_len];
    if content_len > 0 {
        reader.read_exact(&mut buf).map_err(|e| e.to_string())?;
    }
    Ok(HttpReq { method, path, body: String::from_utf8_lossy(&buf).into_owned() })
}

pub fn write_http_json(stream: &mut TcpStream, status: u16, reason: &str, json_body: &str) {
    let hdr = format!(
        "HTTP/1.1 {status} {reason}\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n",
        json_body.len()
    );
    let _ = stream.write_all(hdr.as_bytes());
    let _ = stream.write_all(json_body.as_bytes());
    let _ = stream.flush();
}

pub fn http_json_call(base_url: &str, method: &str, path: &str, body: Option<&str>) -> Result<(u16, String), String> {
    let addr = base_url
        .trim_start_matches("http://")
        .trim_start_matches("https://")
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

    let mut raw = String::new();
    stream.read_to_string(&mut raw).map_err(|e| e.to_string())?;
    let (hdr, resp_body) = raw.split_once("\r\n\r\n").or_else(|| raw.split_once("\n\n")).unwrap_or((&raw, ""));
    let code = hdr.lines().next().and_then(|l| l.split_whitespace().nth(1)).and_then(|s| s.parse().ok()).unwrap_or(500);
    Ok((code, resp_body.to_string()))
}
