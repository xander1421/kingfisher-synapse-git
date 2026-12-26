//! Minimal zero-dependency RFC 8259 JSON parser & serializer for `kf` HTTP & `kf-mcp` JSON-RPC 2.0.

use std::collections::BTreeMap;

#[derive(Debug, Clone, PartialEq)]
pub enum Json {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    Str(String),
    Arr(Vec<Json>),
    Obj(BTreeMap<String, Json>),
}

impl Json {
    pub fn obj(pairs: Vec<(&str, Json)>) -> Self {
        let mut m = BTreeMap::new();
        for (k, v) in pairs { m.insert(k.to_string(), v); }
        Json::Obj(m)
    }

    pub fn get(&self, key: &str) -> Option<&Json> {
        match self { Json::Obj(m) => m.get(key), _ => None }
    }

    pub fn as_str(&self) -> Option<&str> {
        match self { Json::Str(s) => Some(s.as_str()), _ => None }
    }

    pub fn as_i64(&self) -> Option<i64> {
        match self { Json::Int(n) => Some(*n), Json::Float(f) => Some(*f as i64), _ => None }
    }

    pub fn as_bool(&self) -> Option<bool> {
        match self { Json::Bool(b) => Some(*b), _ => None }
    }

    pub fn to_json_string(&self) -> String {
        let mut out = String::new();
        self.write_to(&mut out);
        out
    }

    fn write_to(&self, out: &mut String) {
        match self {
            Json::Null => out.push_str("null"),
            Json::Bool(true) => out.push_str("true"),
            Json::Bool(false) => out.push_str("false"),
            Json::Int(n) => out.push_str(&n.to_string()),
            Json::Float(f) => {
                if f.is_finite() { out.push_str(&format!("{f}")); } else { out.push_str("null"); }
            }
            Json::Str(s) => write_escaped_str(s, out),
            Json::Arr(xs) => {
                out.push('[');
                for (i, x) in xs.iter().enumerate() {
                    if i > 0 { out.push(','); }
                    x.write_to(out);
                }
                out.push(']');
            }
            Json::Obj(m) => {
                out.push('{');
                for (i, (k, v)) in m.iter().enumerate() {
                    if i > 0 { out.push(','); }
                    write_escaped_str(k, out);
                    out.push(':');
                    v.write_to(out);
                }
                out.push('}');
            }
        }
    }
}

pub fn write_escaped_str(s: &str, out: &mut String) {
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
}

struct Parser<'a> {
    b: &'a [u8],
    i: usize,
}

impl<'a> Parser<'a> {
    fn skip_ws(&mut self) {
        while self.i < self.b.len() && matches!(self.b[self.i], b' ' | b'\t' | b'\n' | b'\r') {
            self.i += 1;
        }
    }

    fn peek(&mut self) -> Option<u8> {
        self.skip_ws();
        self.b.get(self.i).copied()
    }

    fn parse_val(&mut self) -> Result<Json, String> {
        match self.peek().ok_or("unexpected EOF")? {
            b'n' => { self.expect_lit(b"null")?; Ok(Json::Null) }
            b't' => { self.expect_lit(b"true")?; Ok(Json::Bool(true)) }
            b'f' => { self.expect_lit(b"false")?; Ok(Json::Bool(false)) }
            b'"' => Ok(Json::Str(self.parse_str()?)),
            b'[' => self.parse_arr(),
            b'{' => self.parse_obj(),
            b'-' | b'0'..=b'9' => self.parse_num(),
            c => Err(format!("unexpected byte '{}' at {}", c as char, self.i)),
        }
    }

    fn expect_lit(&mut self, lit: &[u8]) -> Result<(), String> {
        if self.b[self.i..].starts_with(lit) { self.i += lit.len(); Ok(()) }
        else { Err(format!("expected {} at {}", String::from_utf8_lossy(lit), self.i)) }
    }

    fn parse_str(&mut self) -> Result<String, String> {
        if self.b.get(self.i) != Some(&b'"') { return Err("expected '\"'".into()); }
        self.i += 1;
        let mut s = String::new();
        while self.i < self.b.len() {
            let c = self.b[self.i];
            self.i += 1;
            if c == b'"' { return Ok(s); }
            if c == b'\\' {
                let esc = *self.b.get(self.i).ok_or("EOF in escape")?;
                self.i += 1;
                match esc {
                    b'"' => s.push('"'),
                    b'\\' => s.push('\\'),
                    b'/' => s.push('/'),
                    b'b' => s.push('\u{0008}'),
                    b'f' => s.push('\u{000C}'),
                    b'n' => s.push('\n'),
                    b'r' => s.push('\r'),
                    b't' => s.push('\t'),
                    b'u' => {
                        if self.i + 4 > self.b.len() { return Err("truncated \\uXXXX".into()); }
                        let hex = std::str::from_utf8(&self.b[self.i..self.i + 4]).map_err(|e| e.to_string())?;
                        let code = u16::from_str_radix(hex, 16).map_err(|e| e.to_string())?;
                        self.i += 4;
                        if let Some(ch) = char::from_u32(code as u32) { s.push(ch); }
                    }
                    other => return Err(format!("bad escape \\{}", other as char)),
                }
            } else {
                // Handle UTF-8 multi-byte slices cleanly
                self.i -= 1;
                let rest = std::str::from_utf8(&self.b[self.i..]).map_err(|e| e.to_string())?;
                let ch = rest.chars().next().ok_or("EOF in utf8")?;
                s.push(ch);
                self.i += ch.len_utf8();
            }
        }
        Err("unterminated string".into())
    }

    fn parse_num(&mut self) -> Result<Json, String> {
        let start = self.i;
        let mut is_float = false;
        if self.b.get(self.i) == Some(&b'-') { self.i += 1; }
        while self.i < self.b.len() && self.b[self.i].is_ascii_digit() { self.i += 1; }
        if self.b.get(self.i) == Some(&b'.') {
            is_float = true; self.i += 1;
            while self.i < self.b.len() && self.b[self.i].is_ascii_digit() { self.i += 1; }
        }
        if matches!(self.b.get(self.i), Some(b'e' | b'E')) {
            is_float = true; self.i += 1;
            if matches!(self.b.get(self.i), Some(b'+' | b'-')) { self.i += 1; }
            while self.i < self.b.len() && self.b[self.i].is_ascii_digit() { self.i += 1; }
        }
        let s = std::str::from_utf8(&self.b[start..self.i]).map_err(|e| e.to_string())?;
        if is_float {
            Ok(Json::Float(s.parse::<f64>().map_err(|e| e.to_string())?))
        } else {
            match s.parse::<i64>() {
                Ok(n) => Ok(Json::Int(n)),
                Err(_) => Ok(Json::Float(s.parse::<f64>().map_err(|e| e.to_string())?)),
            }
        }
    }

    fn parse_arr(&mut self) -> Result<Json, String> {
        self.i += 1;
        let mut xs = Vec::new();
        if self.peek() == Some(b']') { self.i += 1; return Ok(Json::Arr(xs)); }
        loop {
            xs.push(self.parse_val()?);
            match self.peek() {
                Some(b',') => { self.i += 1; }
                Some(b']') => { self.i += 1; return Ok(Json::Arr(xs)); }
                _ => return Err(format!("expected ',' or ']' at {}", self.i)),
            }
        }
    }

    fn parse_obj(&mut self) -> Result<Json, String> {
        self.i += 1;
        let mut m = BTreeMap::new();
        if self.peek() == Some(b'}') { self.i += 1; return Ok(Json::Obj(m)); }
        loop {
            self.skip_ws();
            let k = self.parse_str()?;
            if self.peek() != Some(b':') { return Err(format!("expected ':' at {}", self.i)); }
            self.i += 1;
            let v = self.parse_val()?;
            m.insert(k, v);
            match self.peek() {
                Some(b',') => { self.i += 1; }
                Some(b'}') => { self.i += 1; return Ok(Json::Obj(m)); }
                _ => return Err(format!("expected ',' or '}}' at {}", self.i)),
            }
        }
    }
}

pub fn parse_json(s: &str) -> Result<Json, String> {
    let mut p = Parser { b: s.as_bytes(), i: 0 };
    let v = p.parse_val()?;
    p.skip_ws();
    if p.i != p.b.len() { return Err(format!("trailing chars at {}", p.i)); }
    Ok(v)
}
