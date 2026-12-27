/* Pure C99 Zero-Float Reference Kernel for S283 KFLO v2 (Linux x86-64 & macOS Apple Silicon ARM64).
 *
 * Usage:
 *   kflo2_cpu <bricks.kflo2> <input_state.bin> <out_delta.bin> [sign_override_csv]
 *
 * input_state.bin layout:
 *   int32[H] u_q24   (L2-normalized L_router activation in Q24)
 *   int32[H] mu_q24  (shared background centroid in Q24)
 *   int32[I] or int64[I] x_q24 (layer input activation in Q24)
 *
 * Output:
 *   Writes int32[O] delta_q24 to <out_delta.bin> and prints deterministic SHA-256 digest + margins.
 *   Refuses (exit 2) on ANY magic/version/SHA-256 tamper mismatch!
 */
#include "kflo2_common.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t *read_all(const char *path, size_t *out_len) {
    FILE *f = fopen(path, "rb");
    if (!f) { fprintf(stderr, "REFUSING: cannot open %s\n", path); exit(2); }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    if (sz <= 0) { fprintf(stderr, "REFUSING: empty file %s\n", path); exit(2); }
    rewind(f);
    uint8_t *buf = (uint8_t *)malloc((size_t)sz);
    if (!buf || fread(buf, 1, (size_t)sz, f) != (size_t)sz) {
        fprintf(stderr, "REFUSING: short read %s\n", path); exit(2);
    }
    fclose(f);
    *out_len = (size_t)sz;
    return buf;
}

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "usage: %s <bricks.kflo2> <input_state.bin> <out_delta.bin> [sign_csv]\n", argv[0]);
        return 2;
    }
    size_t flen = 0;
    uint8_t *raw = read_all(argv[1], &flen);
    Kflo2Header hdr;
    int vrc = kflo2_verify_and_validate(raw, flen, &hdr);
    if (vrc != 0) {
        fprintf(stderr, "REFUSING: header/SHA-256/bounds validation failed (code=%d)\n", vrc);
        free(raw);
        return 2;
    }
    const Kflo2BrickDesc *descs = (const Kflo2BrickDesc *)(raw + 64);
    const uint8_t *body = raw + 64 + (size_t)hdr.n_bricks * sizeof(Kflo2BrickDesc);

    int32_t signs[KFLO2_MAX_BRICKS];
    for (uint32_t b = 0; b < hdr.n_bricks; ++b) signs[b] = descs[b].sign;
    if (argc >= 5 && argv[4][0] != '\0') {
        if (kflo2_parse_sign_csv(argv[4], hdr.n_bricks, signs) != 0) {
            fprintf(stderr, "REFUSING: invalid sign override CSV '%s'\n", argv[4]);
            free(raw);
            return 2;
        }
    }

    size_t ilen = 0;
    uint8_t *in_raw = read_all(argv[2], &ilen);
    uint32_t H = hdr.hidden_dim, I = (hdr.in_dim ? hdr.in_dim : hdr.hidden_dim), O = hdr.out_dim, R = hdr.rank;
    size_t exp_i32 = ((size_t)2 * (size_t)H + (size_t)I) * sizeof(int32_t);
    size_t exp_i64 = (size_t)2 * (size_t)H * sizeof(int32_t) + (size_t)I * sizeof(int64_t);
    if (ilen != exp_i32 && ilen != exp_i64) {
        fprintf(stderr, "REFUSING: input_state.bin size %zu != expected %zu (i32) or %zu (i64)\n", ilen, exp_i32, exp_i64);
        return 2;
    }
    const int32_t *u_q24  = (const int32_t *)in_raw;
    const int32_t *mu_q24 = u_q24 + H;
    int32_t *x_q24 = (int32_t *)malloc((size_t)I * sizeof(int32_t));
    int x_shift = 0;
    if (ilen == exp_i64) {
        int64_t *x_i64 = (int64_t *)malloc((size_t)I * sizeof(int64_t));
        memcpy(x_i64, in_raw + (size_t)2 * (size_t)H * sizeof(int32_t), (size_t)I * sizeof(int64_t));
        x_shift = kflo2_compute_x_shift_i64(x_i64, I);
        kflo2_rescale_x_i64(x_i64, I, x_shift, x_q24);
        free(x_i64);
    } else {
        memcpy(x_q24, mu_q24 + H, (size_t)I * sizeof(int32_t));
    }

    int32_t *z_q24 = (int32_t *)malloc((size_t)H * sizeof(int32_t));
    normalize_q24_i32(u_q24, mu_q24, H, z_q24);

    int64_t *accum_q24 = (int64_t *)calloc(O, sizeof(int64_t));
    int64_t *tmp_r = (int64_t *)malloc((size_t)R * sizeof(int64_t));

    for (uint32_t b = 0; b < hdr.n_bricks; ++b) {
        const Kflo2BrickDesc *bd = &descs[b];
        const int32_t *keys = (const int32_t *)(body + bd->off_keys);
        const int32_t *taus = (const int32_t *)(body + bd->off_taus);
        int32_t margin_q24 = eval_brick_gate_q24(z_q24, keys, taus, bd->n_keys, H);
        int fired = (signs[b] != 0 && margin_q24 > 0);
        printf("  brick[%u] sign=%d margin_q24=%d fired=%d\n", b, signs[b], margin_q24, fired);
        if (!fired) continue;

        const int32_t *A = (const int32_t *)(body + bd->off_a); /* [I, R] */
        const int32_t *B = (const int32_t *)(body + bd->off_b); /* [R, O] */
        for (uint32_t r = 0; r < R; ++r) {
            __int128 acc = 0;
            for (uint32_t i = 0; i < I; ++i) {
                acc += (__int128)x_q24[i] * (__int128)A[(size_t)i * R + r];
            }
            /* Keep Q24 precision after dividing out qa */
            tmp_r[r] = rshift_odd_i128(acc, bd->qa);
        }
        int total_shift = bd->qb + (int)hdr.scale_shift - x_shift;
        for (uint32_t o = 0; o < O; ++o) {
            __int128 acc = 0;
            for (uint32_t r = 0; r < R; ++r) {
                acc += (__int128)tmp_r[r] * (__int128)B[(size_t)r * O + o];
            }
            int64_t delta = mul_rshift_odd_i128(acc, bd->scale_num, signs[b], total_shift);
            accum_q24[o] = kflo2_sat_add_i64_sym(accum_q24[o], delta);
        }
    }

    int32_t *out_q24 = (int32_t *)malloc((size_t)O * sizeof(int32_t));
    for (uint32_t o = 0; o < O; ++o) {
        int64_t v = accum_q24[o];
        if (v > INT32_MAX) v = INT32_MAX;
        if (v < -INT32_MAX) v = -INT32_MAX;
        out_q24[o] = (int32_t)v;
    }

    FILE *fo = fopen(argv[3], "wb");
    if (!fo || fwrite(out_q24, sizeof(int32_t), O, fo) != O) {
        fprintf(stderr, "REFUSING: failed writing %s\n", argv[3]); return 2;
    }
    fclose(fo);

    uint8_t out_dig[32];
    sha256_bytes((const uint8_t *)out_q24, (size_t)O * sizeof(int32_t), out_dig);
    printf("OUT_SHA256=");
    for (int i = 0; i < 32; ++i) printf("%02x", out_dig[i]);
    uint32_t n_preview = (O < 4u) ? O : 4u;
    printf(" qx=%d out[0..%u]=[", KFLO2_Q24_SHIFT - x_shift, n_preview ? n_preview - 1u : 0u);
    for (uint32_t i = 0; i < n_preview; ++i) printf("%s%d", i ? "," : "", out_q24[i]);
    printf("]\n");

    free(out_q24); free(tmp_r); free(accum_q24); free(z_q24); free(x_q24); free(in_raw); free(raw);
    return 0;
}
