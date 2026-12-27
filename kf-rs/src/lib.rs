pub mod http_ipc;
pub mod json;
pub mod kflo2;
pub mod sha256;
pub mod toml_cfg;

#[cfg(test)]
mod tests {
    use super::*;

    fn mk_kflo2_file(
        h: u32,
        i_dim: u32,
        o_dim: u32,
        r_dim: u32,
        scale_shift: u32,
        bricks: &[(i32, i64, i32, i32, Vec<i32>, Vec<i32>, Vec<i32>, Vec<i32>)],
    ) -> Vec<u8> {
        let mut body = Vec::new();
        let mut table = Vec::new();
        for (sign, scale_num, qa, qb, keys, taus, a, b) in bricks {
            let off_keys = body.len() as u64;
            for &x in keys { body.extend_from_slice(&x.to_le_bytes()); }
            let off_taus = body.len() as u64;
            for &x in taus { body.extend_from_slice(&x.to_le_bytes()); }
            let off_a = body.len() as u64;
            for &x in a { body.extend_from_slice(&x.to_le_bytes()); }
            let off_b = body.len() as u64;
            for &x in b { body.extend_from_slice(&x.to_le_bytes()); }

            table.extend_from_slice(&(taus.len() as u32).to_le_bytes());
            table.extend_from_slice(&sign.to_le_bytes());
            table.extend_from_slice(&scale_num.to_le_bytes());
            table.extend_from_slice(&qa.to_le_bytes());
            table.extend_from_slice(&qb.to_le_bytes());
            table.extend_from_slice(&off_keys.to_le_bytes());
            table.extend_from_slice(&off_taus.to_le_bytes());
            table.extend_from_slice(&off_a.to_le_bytes());
            table.extend_from_slice(&off_b.to_le_bytes());
        }
        let mut payload = table;
        payload.extend_from_slice(&body);
        let mut hdr = Vec::new();
        hdr.extend_from_slice(b"KFL2");
        hdr.extend_from_slice(&2u32.to_le_bytes());
        hdr.extend_from_slice(&(bricks.len() as u32).to_le_bytes());
        hdr.extend_from_slice(&h.to_le_bytes());
        hdr.extend_from_slice(&o_dim.to_le_bytes());
        hdr.extend_from_slice(&r_dim.to_le_bytes());
        hdr.extend_from_slice(&scale_shift.to_le_bytes());
        hdr.extend_from_slice(&i_dim.to_le_bytes());
        let dig = sha256::sha256_two(&hdr, &payload);
        hdr.extend_from_slice(&dig);
        let mut raw = hdr;
        raw.extend_from_slice(&payload);
        raw
    }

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
        let deep = "[".repeat(120) + &"]".repeat(120);
        assert!(json::parse_json(&deep).is_err());

        let big = format!("\"{}\"", "a".repeat(256 * 1024));
        let t0 = std::time::Instant::now();
        let v = json::parse_json(&big).unwrap();
        assert_eq!(v.as_str().unwrap().len(), 256 * 1024);
        assert!(t0.elapsed().as_millis() < 250);

        let sur = json::parse_json(r#""\uD83D\uDE80""#).unwrap();
        assert_eq!(sur.as_str().unwrap(), "\u{1F680}");
        assert!(json::parse_json("{\"a\":\"\\u123\u{00E9}\"}").is_err());
    }

    #[test]
    fn test_security_guards_ssh_origin_and_toml() {
        assert!(kflo2::validate_ssh_host("-oProxyCommand=id").is_err());
        assert!(kflo2::validate_ssh_host("macbox;rm -rf /").is_err());
        assert!(kflo2::validate_ssh_host("macbox").is_ok());

        let mk_req = |host: &str, origin: &str, ct: Option<&str>| http_ipc::HttpReq {
            method: "POST".into(), path: "/bricks/sign".into(), query: String::new(),
            host: Some(host.into()), origin: Some(origin.into()),
            content_type: ct.map(|s| s.into()), body: String::new(),
        };
        assert!(!http_ipc::is_loopback_origin_and_host(&mk_req("127.0.0.1:8765", "https://evil.example", Some("application/json"))));
        assert!(http_ipc::is_loopback_origin_and_host(&mk_req("127.0.0.1:8765", "http://127.0.0.1:8765", Some("application/json"))));
        assert!(http_ipc::is_loopback_origin_and_host(&mk_req("[::1]:8765", "http://[::1]:8765", Some("application/json"))));
        // A7-M7: Cross-port localhost CSRF and text/plain POST rejected!
        assert!(!http_ipc::is_loopback_origin_and_host(&mk_req("127.0.0.1:8765", "http://localhost:19951", Some("application/json"))));
        assert!(!http_ipc::is_loopback_origin_and_host(&mk_req("127.0.0.1:8765", "http://127.0.0.1:8765", Some("text/plain"))));
        assert!(!http_ipc::is_loopback_origin_and_host(&mk_req("127.0.0.1:8765", "http://localhost:evil@attacker.com", Some("application/json"))));
        // A7-M8: --allow-remote still blocks mismatched Origin
        assert!(!http_ipc::check_origin_and_host(&mk_req("127.0.0.1:8765", "https://evil.example", Some("application/json")), true));

        // A7-H2 & M3: python_bin, unknown keys, and float sign rejected in kf.toml
        let tmp = std::env::temp_dir().join(format!("kf_toml_test_{}.toml", std::process::id()));
        std::fs::write(&tmp, "[anchor]\npython_bin = \"./evil.sh\"\n").unwrap();
        assert!(toml_cfg::load_kf_toml(&tmp).is_err());
        std::fs::write(&tmp, "[[bricks]]\nname = \"a\"\npath = \"a.kfbrick\"\nsign = -1.0\n").unwrap();
        assert!(toml_cfg::load_kf_toml(&tmp).is_err());
        std::fs::write(&tmp, "[[bricks]]\nname = \"a\"\npath = \"a.kfbrick\"\nsha265 = \"deadbeef\"\n").unwrap();
        assert!(toml_cfg::load_kf_toml(&tmp).is_err());
        let _ = std::fs::remove_file(&tmp);
    }

    #[test]
    fn test_kflo2_dynamic_qx_odd_symmetry_and_tamper() {
        let q24 = 1i32 << 24;
        let raw = mk_kflo2_file(
            2, 2, 2, 1, 20,
            &[(1, 2i64 << 20, 20, 20, vec![q24, 0], vec![q24 / 2], vec![1 << 15, 1 << 14], vec![1 << 15, -(1 << 15)])],
        );
        let kf = kflo2::parse_and_verify(&raw).expect("valid kflo2");

        let mut bad_h = raw.clone();
        bad_h[24] ^= 1;
        assert!(kflo2::parse_and_verify(&bad_h).is_err());
        let mut bad_p = raw.clone();
        *bad_p.last_mut().unwrap() ^= 1;
        assert!(kflo2::parse_and_verify(&bad_p).is_err());

        let mut in_raw = Vec::new();
        in_raw.extend_from_slice(&q24.to_le_bytes());
        in_raw.extend_from_slice(&0i32.to_le_bytes());
        in_raw.extend_from_slice(&0i32.to_le_bytes());
        in_raw.extend_from_slice(&0i32.to_le_bytes());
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

    #[test]
    fn test_kflo2_adversarial_bounds_saturation_and_gate_margin() {
        // A1-HIGH-2: unbounded scale_num (> 2^32) must be rejected by parse_and_verify!
        let bad_scale = mk_kflo2_file(
            1, 1, 1, 1, 0,
            &[(1, 1i64 << 60, 0, 0, vec![1 << 24], vec![0], vec![1], vec![1])],
        );
        assert!(kflo2::parse_and_verify(&bad_scale).is_err());

        // A1-MEDIUM-3 & MEDIUM-6: O=1, tau=i32::MIN gate margin (no int32 overflow!) + symmetric saturation +-i32::MAX
        let sat_raw = mk_kflo2_file(
            1, 1, 1, 1, 0,
            &[
                (1, 1i64 << 32, 0, 0, vec![i32::MAX], vec![i32::MIN], vec![i32::MAX], vec![i32::MAX]),
                (1, 1i64 << 32, 0, 0, vec![i32::MAX], vec![i32::MIN], vec![i32::MAX], vec![i32::MAX]),
            ],
        );
        let kf = kflo2::parse_and_verify(&sat_raw).expect("valid saturated kflo2");
        let mut in_raw = Vec::new();
        in_raw.extend_from_slice(&(1i32 << 24).to_le_bytes()); // u
        in_raw.extend_from_slice(&0i32.to_le_bytes());         // mu
        in_raw.extend_from_slice(&i64::MAX.to_le_bytes());     // x_i64
        let r_pos = kflo2::execute_zero_fp(&kf, &in_raw, Some(&[1, 1])).unwrap();
        let r_neg = kflo2::execute_zero_fp(&kf, &in_raw, Some(&[-1, -1])).unwrap();
        assert!(r_pos.margins[0].2 && r_pos.margins[1].2, "gate must fire without int32 overflow");
        let y_pos = i32::from_le_bytes(r_pos.out_bytes[0..4].try_into().unwrap());
        let y_neg = i32::from_le_bytes(r_neg.out_bytes[0..4].try_into().unwrap());
        assert_eq!(y_pos, i32::MAX);
        assert_eq!(y_neg, -i32::MAX);
        assert_eq!(y_neg as i64, -(y_pos as i64));
    }
}
