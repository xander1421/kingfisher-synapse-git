pub mod http_ipc;
pub mod json;
pub mod kflo2;
pub mod sha256;
pub mod toml_cfg;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_sha256_fips_vectors() {
        assert_eq!(
            sha256::to_hex(&sha256::sha256_bytes(b"")),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        );
        assert_eq!(
            sha256::to_hex(&sha256::sha256_bytes(b"abc")),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
    }

    #[test]
    fn test_json_roundtrip() {
        let j = json::Json::obj(vec![
            ("a", json::Json::Int(-42)),
            ("b", json::Json::Bool(true)),
            ("c", json::Json::Str("line1\n\"quoted\"".into())),
            ("d", json::Json::Arr(vec![json::Json::Null, json::Json::Int(7)])),
        ]);
        let s = j.to_json_string();
        assert_eq!(json::parse_json(&s).unwrap(), j);
    }

    #[test]
    fn test_json_dos_guards_and_surrogates() {
        // C3: deep nesting rejected without stack overflow
        let deep = "[".repeat(120) + &"]".repeat(120);
        assert!(json::parse_json(&deep).is_err());

        // C3: 256 KB string parses in O(N) time
        let big = format!("\"{}\"", "a".repeat(256 * 1024));
        let t0 = std::time::Instant::now();
        let v = json::parse_json(&big).unwrap();
        assert_eq!(v.as_str().unwrap().len(), 256 * 1024);
        assert!(t0.elapsed().as_millis() < 250);

        // L3: UTF-16 surrogate pair decodes cleanly
        let sur = json::parse_json(r#""\uD83D\uDE80""#).unwrap();
        assert_eq!(sur.as_str().unwrap(), "\u{1F680}");

        // R1: Multi-byte UTF-8 inside \uXXXX returns Err instead of panicking on char boundary
        assert!(json::parse_json("{\"a\":\"\\u123\u{00E9}\"}").is_err());
    }

    #[test]
    fn test_security_guards_ssh_and_origin() {
        // C1: SSH option & shell injection rejected
        assert!(kflo2::validate_ssh_host("-oProxyCommand=id").is_err());
        assert!(kflo2::validate_ssh_host("macbox;rm -rf /").is_err());
        assert!(kflo2::validate_ssh_host("macbox").is_ok());

        // C1: Non-loopback Origin / Host rejected
        let evil_req = http_ipc::HttpReq {
            method: "POST".into(), path: "/bricks/sign".into(), query: String::new(),
            host: Some("127.0.0.1:8765".into()),
            origin: Some("https://evil.example".into()),
            body: String::new(),
        };
        assert!(!http_ipc::is_loopback_origin_and_host(&evil_req));
        let ok_req = http_ipc::HttpReq {
            method: "POST".into(), path: "/bricks/sign".into(), query: String::new(),
            host: Some("127.0.0.1:8765".into()),
            origin: Some("http://127.0.0.1:8765".into()),
            body: String::new(),
        };
        assert!(http_ipc::is_loopback_origin_and_host(&ok_req));

        // R3: IPv6 loopback [::1] accepted; malformed userinfo/port spoof rejected
        let ipv6_req = http_ipc::HttpReq {
            method: "GET".into(), path: "/health".into(), query: String::new(),
            host: Some("[::1]:8765".into()),
            origin: Some("http://[::1]:8765".into()),
            body: String::new(),
        };
        assert!(http_ipc::is_loopback_origin_and_host(&ipv6_req));
        let spoof_req = http_ipc::HttpReq {
            method: "POST".into(), path: "/bricks/sign".into(), query: String::new(),
            host: Some("127.0.0.1:8765".into()),
            origin: Some("http://localhost:evil@attacker.com".into()),
            body: String::new(),
        };
        assert!(!http_ipc::is_loopback_origin_and_host(&spoof_req));
    }

    #[test]
    fn test_kflo2_dynamic_qx_odd_symmetry_and_tamper() {
        // Build a minimal valid 1-brick KFL2 binary (H=2, I=2, O=2, R=1, scale_shift=20)
        let (h, i_dim, o_dim, r_dim, scale_shift) = (2u32, 2u32, 2u32, 1u32, 20u32);
        let q24 = 1i32 << 24;
        let mut body = Vec::new();
        let off_keys = body.len() as u64;
        body.extend_from_slice(&q24.to_le_bytes());
        body.extend_from_slice(&0i32.to_le_bytes());
        let off_taus = body.len() as u64;
        body.extend_from_slice(&(q24 / 2).to_le_bytes());
        let off_a = body.len() as u64;
        body.extend_from_slice(&(1i32 << 15).to_le_bytes());
        body.extend_from_slice(&(1i32 << 14).to_le_bytes());
        let off_b = body.len() as u64;
        body.extend_from_slice(&(1i32 << 15).to_le_bytes());
        body.extend_from_slice(&(-(1i32 << 15)).to_le_bytes());

        let mut table = Vec::new();
        table.extend_from_slice(&1u32.to_le_bytes()); // n_keys
        table.extend_from_slice(&1i32.to_le_bytes()); // sign
        table.extend_from_slice(&(2i64 << 20).to_le_bytes()); // scale_num = 2.0
        table.extend_from_slice(&20i32.to_le_bytes()); // qa
        table.extend_from_slice(&20i32.to_le_bytes()); // qb
        table.extend_from_slice(&off_keys.to_le_bytes());
        table.extend_from_slice(&off_taus.to_le_bytes());
        table.extend_from_slice(&off_a.to_le_bytes());
        table.extend_from_slice(&off_b.to_le_bytes());

        let mut payload = table;
        payload.extend_from_slice(&body);
        let mut hdr = Vec::new();
        hdr.extend_from_slice(b"KFL2");
        hdr.extend_from_slice(&2u32.to_le_bytes());
        hdr.extend_from_slice(&1u32.to_le_bytes());
        hdr.extend_from_slice(&h.to_le_bytes());
        hdr.extend_from_slice(&o_dim.to_le_bytes());
        hdr.extend_from_slice(&r_dim.to_le_bytes());
        hdr.extend_from_slice(&scale_shift.to_le_bytes());
        hdr.extend_from_slice(&i_dim.to_le_bytes());
        let dig = sha256::sha256_two(&hdr, &payload);
        hdr.extend_from_slice(&dig);
        let mut raw = hdr;
        raw.extend_from_slice(&payload);

        let kf = kflo2::parse_and_verify(&raw).expect("valid kflo2");
        // Tamper 1 bit in header (byte 24 scale_shift) and 1 bit in payload
        let mut bad_h = raw.clone();
        bad_h[24] ^= 1;
        assert!(kflo2::parse_and_verify(&bad_h).is_err());
        let mut bad_p = raw.clone();
        *bad_p.last_mut().unwrap() ^= 1;
        assert!(kflo2::parse_and_verify(&bad_p).is_err());

        // Outlier input x = [+239.0, -137.0] in Q24 int64 -> triggers dynamic qx = 22 (x_shift = 2; safe margin <= 2^30)
        let mut in_raw = Vec::new();
        in_raw.extend_from_slice(&q24.to_le_bytes());
        in_raw.extend_from_slice(&0i32.to_le_bytes()); // u
        in_raw.extend_from_slice(&0i32.to_le_bytes());
        in_raw.extend_from_slice(&0i32.to_le_bytes()); // mu
        in_raw.extend_from_slice(&(239i64 << 24).to_le_bytes());
        in_raw.extend_from_slice(&(-137i64 << 24).to_le_bytes());

        let r_pos = kflo2::execute_zero_fp(&kf, &in_raw, Some(&[1])).unwrap();
        let r_neg = kflo2::execute_zero_fp(&kf, &in_raw, Some(&[-1])).unwrap();
        let r_zer = kflo2::execute_zero_fp(&kf, &in_raw, Some(&[0])).unwrap();
        assert_eq!(r_pos.qx, 22);
        assert!(r_pos.l1_sum > 0);
        assert_eq!(r_zer.l1_sum, 0);
        for (a, b) in r_pos.out_bytes.chunks_exact(4).zip(r_neg.out_bytes.chunks_exact(4)) {
            let va = i32::from_le_bytes([a[0], a[1], a[2], a[3]]);
            let vb = i32::from_le_bytes([b[0], b[1], b[2], b[3]]);
            assert_eq!(vb, -va);
        }

        // M4 regression: 0xffffffff and i64::MAX must NOT round-overflow int32 and flip sign!
        for extreme in [0xffff_ffff_i64, i64::MAX] {
            let mut in_ext = Vec::new();
            in_ext.extend_from_slice(&q24.to_le_bytes());
            in_ext.extend_from_slice(&0i32.to_le_bytes());
            in_ext.extend_from_slice(&0i32.to_le_bytes());
            in_ext.extend_from_slice(&0i32.to_le_bytes());
            in_ext.extend_from_slice(&extreme.to_le_bytes());
            in_ext.extend_from_slice(&0i64.to_le_bytes());
            let r_ext = kflo2::execute_zero_fp(&kf, &in_ext, Some(&[1])).unwrap();
            let y0 = i32::from_le_bytes(r_ext.out_bytes[0..4].try_into().unwrap());
            let y1 = i32::from_le_bytes(r_ext.out_bytes[4..8].try_into().unwrap());
            assert!(y0 > 0 && y1 < 0, "int32 wrap sign flip on extreme={extreme}: y0={y0}, y1={y1}");
        }
    }
}
