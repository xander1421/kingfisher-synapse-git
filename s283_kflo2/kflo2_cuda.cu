/* Pure Integer CUDA Kernel for S283 KFLO v2 (NVIDIA RTX 4070 Ti SUPER).
 *
 * ZERO floats, ZERO libm, 100% memcmp bit-identical to kflo2_cpu.c on x86-64 Linux & ARM64 macOS!
 */
#include "kflo2_common.h"
#include <cuda_runtime.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CUDA_OK(call) do { \
    cudaError_t _e = (call); \
    if (_e != cudaSuccess) { \
        fprintf(stderr, "CUDA ERR %s:%d: %s\n", __FILE__, __LINE__, cudaGetErrorString(_e)); \
        exit(2); \
    } \
} while (0)

__global__ void k_compute_x_shift_and_rescale(
    const int64_t * __restrict__ x_i64,
    uint32_t I,
    int32_t * __restrict__ x_out_i32,
    int32_t * __restrict__ shift_out
) {
    if (blockIdx.x == 0 && threadIdx.x == 0) {
        int sh = kflo2_compute_x_shift_i64(x_i64, I);
        kflo2_rescale_x_i64(x_i64, I, sh, x_out_i32);
        *shift_out = sh;
    }
}

__global__ void k_normalize_q24(
    const int32_t * __restrict__ u_q24,
    const int32_t * __restrict__ mu_q24,
    uint32_t H,
    int32_t * __restrict__ z_out_q24
) {
    if (blockIdx.x == 0 && threadIdx.x == 0) {
        normalize_q24_i32(u_q24, mu_q24, H, z_out_q24);
    }
}

__global__ void k_eval_gate_q24(
    const int32_t * __restrict__ z_q24,
    const int32_t * __restrict__ keys_q24,
    const int32_t * __restrict__ taus_q24,
    uint32_t n_keys,
    uint32_t H,
    int32_t * __restrict__ margin_out
) {
    if (blockIdx.x == 0 && threadIdx.x == 0) {
        *margin_out = eval_brick_gate_q24(z_q24, keys_q24, taus_q24, n_keys, H);
    }
}

__global__ void k_lora_stage1(
    const int32_t * __restrict__ x_q24,
    const int32_t * __restrict__ A,
    int64_t * __restrict__ tmp_r,
    uint32_t H, uint32_t R, int qa
) {
    uint32_t r = blockIdx.x * blockDim.x + threadIdx.x;
    if (r >= R) return;
    __int128 acc = 0;
    for (uint32_t i = 0; i < H; ++i) {
        acc += (__int128)x_q24[i] * (__int128)A[(size_t)i * R + r];
    }
    tmp_r[r] = rshift_odd_i128(acc, qa);
}

__global__ void k_lora_stage2_accum(
    const int64_t * __restrict__ tmp_r,
    const int32_t * __restrict__ B,
    int64_t * __restrict__ accum_q24,
    uint32_t R, uint32_t O, int64_t scale_num, int32_t sign, int total_shift
) {
    uint32_t o = blockIdx.x * blockDim.x + threadIdx.x;
    if (o >= O) return;
    __int128 acc = 0;
    for (uint32_t r = 0; r < R; ++r) {
        acc += (__int128)tmp_r[r] * (__int128)B[(size_t)r * O + o];
    }
    int64_t delta = mul_rshift_odd_i128(acc, scale_num, sign, total_shift);
    accum_q24[o] = kflo2_sat_add_i64_sym(accum_q24[o], delta);
}

__global__ void k_clamp_out(const int64_t * __restrict__ accum_q24, int32_t * __restrict__ out_q24, uint32_t O) {
    uint32_t o = blockIdx.x * blockDim.x + threadIdx.x;
    if (o >= O) return;
    int64_t v = accum_q24[o];
    if (v > INT32_MAX) v = INT32_MAX;
    if (v < -INT32_MAX) v = -INT32_MAX;
    out_q24[o] = (int32_t)v;
}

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
        return 2;
    }
    const Kflo2BrickDesc *descs = (const Kflo2BrickDesc *)(raw + 64);
    const uint8_t *body = raw + 64 + (size_t)hdr.n_bricks * sizeof(Kflo2BrickDesc);

    int32_t signs[KFLO2_MAX_BRICKS];
    for (uint32_t b = 0; b < hdr.n_bricks; ++b) signs[b] = descs[b].sign;
    if (argc >= 5 && argv[4][0] != '\0') {
        if (kflo2_parse_sign_csv(argv[4], hdr.n_bricks, signs) != 0) {
            fprintf(stderr, "REFUSING: invalid sign override CSV '%s'\n", argv[4]);
            return 2;
        }
    }

    size_t ilen = 0;
    uint8_t *in_raw = read_all(argv[2], &ilen);
    uint32_t H = hdr.hidden_dim, I = (hdr.in_dim ? hdr.in_dim : hdr.hidden_dim), O = hdr.out_dim, R = hdr.rank;
    size_t exp_i32 = ((size_t)2 * (size_t)H + (size_t)I) * sizeof(int32_t);
    size_t exp_i64 = (size_t)2 * (size_t)H * sizeof(int32_t) + (size_t)I * sizeof(int64_t);
    if (ilen != exp_i32 && ilen != exp_i64) {
        fprintf(stderr, "REFUSING: input_state.bin size mismatch\n"); return 2;
    }
    const int32_t *u_q24  = (const int32_t *)in_raw;
    const int32_t *mu_q24 = u_q24 + H;

    int32_t *d_u = NULL, *d_mu = NULL, *d_z = NULL, *d_keys = NULL, *d_taus = NULL, *d_margin = NULL, *d_xshift = NULL;
    int32_t *d_x = NULL, *d_A = NULL, *d_B = NULL, *d_out = NULL;
    int64_t *d_xi64 = NULL, *d_tmp_r = NULL, *d_accum = NULL;
    CUDA_OK(cudaMalloc(&d_u, (size_t)H * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_mu, (size_t)H * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_z, (size_t)H * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_keys, (size_t)KFLO2_MAX_KEYS * H * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_taus, (size_t)KFLO2_MAX_KEYS * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_margin, sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_xshift, sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_x, (size_t)I * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_A, (size_t)I * R * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_B, (size_t)R * O * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_tmp_r, (size_t)R * sizeof(int64_t)));
    CUDA_OK(cudaMalloc(&d_accum, (size_t)O * sizeof(int64_t)));
    CUDA_OK(cudaMalloc(&d_out, (size_t)O * sizeof(int32_t)));

    CUDA_OK(cudaMemcpy(d_u, u_q24, (size_t)H * sizeof(int32_t), cudaMemcpyHostToDevice));
    CUDA_OK(cudaMemcpy(d_mu, mu_q24, (size_t)H * sizeof(int32_t), cudaMemcpyHostToDevice));
    int32_t x_shift = 0;
    if (ilen == exp_i64) {
        CUDA_OK(cudaMalloc(&d_xi64, (size_t)I * sizeof(int64_t)));
        CUDA_OK(cudaMemcpy(d_xi64, in_raw + (size_t)2 * (size_t)H * sizeof(int32_t), (size_t)I * sizeof(int64_t), cudaMemcpyHostToDevice));
        k_compute_x_shift_and_rescale<<<1, 1>>>(d_xi64, I, d_x, d_xshift);
        CUDA_OK(cudaGetLastError());
        CUDA_OK(cudaMemcpy(&x_shift, d_xshift, sizeof(int32_t), cudaMemcpyDeviceToHost));
    } else {
        CUDA_OK(cudaMemcpy(d_x, mu_q24 + H, (size_t)I * sizeof(int32_t), cudaMemcpyHostToDevice));
    }
    CUDA_OK(cudaMemset(d_accum, 0, (size_t)O * sizeof(int64_t)));
    k_normalize_q24<<<1, 1>>>(d_u, d_mu, H, d_z);
    CUDA_OK(cudaGetLastError());

    for (uint32_t b = 0; b < hdr.n_bricks; ++b) {
        const Kflo2BrickDesc *bd = &descs[b];
        CUDA_OK(cudaMemcpy(d_keys, body + bd->off_keys, (size_t)bd->n_keys * H * sizeof(int32_t), cudaMemcpyHostToDevice));
        CUDA_OK(cudaMemcpy(d_taus, body + bd->off_taus, (size_t)bd->n_keys * sizeof(int32_t), cudaMemcpyHostToDevice));
        k_eval_gate_q24<<<1, 1>>>(d_z, d_keys, d_taus, bd->n_keys, H, d_margin);
        CUDA_OK(cudaGetLastError());
        int32_t margin_q24 = -INT32_MAX;
        CUDA_OK(cudaMemcpy(&margin_q24, d_margin, sizeof(int32_t), cudaMemcpyDeviceToHost));
        int fired = (signs[b] != 0 && margin_q24 > 0);
        printf("  brick[%u] sign=%d margin_q24=%d fired=%d\n", b, signs[b], margin_q24, fired);
        if (!fired) continue;

        CUDA_OK(cudaMemcpy(d_A, body + bd->off_a, (size_t)I * R * sizeof(int32_t), cudaMemcpyHostToDevice));
        CUDA_OK(cudaMemcpy(d_B, body + bd->off_b, (size_t)R * O * sizeof(int32_t), cudaMemcpyHostToDevice));
        k_lora_stage1<<<(R + 63) / 64, 64>>>(d_x, d_A, d_tmp_r, I, R, bd->qa);
        CUDA_OK(cudaGetLastError());
        k_lora_stage2_accum<<<(O + 255) / 256, 256>>>(
            d_tmp_r, d_B, d_accum, R, O, bd->scale_num, signs[b], bd->qb + (int)hdr.scale_shift - x_shift
        );
        CUDA_OK(cudaGetLastError());
    }
    k_clamp_out<<<(O + 255) / 256, 256>>>(d_accum, d_out, O);
    CUDA_OK(cudaGetLastError());
    CUDA_OK(cudaDeviceSynchronize());

    int32_t *out_q24 = (int32_t *)malloc((size_t)O * sizeof(int32_t));
    CUDA_OK(cudaMemcpy(out_q24, d_out, (size_t)O * sizeof(int32_t), cudaMemcpyDeviceToHost));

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

    if (d_xi64) cudaFree(d_xi64);
    cudaFree(d_u); cudaFree(d_mu); cudaFree(d_z); cudaFree(d_keys); cudaFree(d_taus); cudaFree(d_margin); cudaFree(d_xshift);
    cudaFree(d_x); cudaFree(d_A); cudaFree(d_B); cudaFree(d_tmp_r); cudaFree(d_accum); cudaFree(d_out);
    free(out_q24); free(in_raw); free(raw);
    return 0;
}
