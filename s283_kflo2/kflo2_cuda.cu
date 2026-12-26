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
    __int128 scaled = acc * (__int128)scale_num * (__int128)sign;
    accum_q24[o] += rshift_odd_i128(scaled, total_shift);
}

__global__ void k_clamp_out(const int64_t * __restrict__ accum_q24, int32_t * __restrict__ out_q24, uint32_t O) {
    uint32_t o = blockIdx.x * blockDim.x + threadIdx.x;
    if (o >= O) return;
    int64_t v = accum_q24[o];
    if (v > INT32_MAX) v = INT32_MAX;
    if (v < INT32_MIN) v = INT32_MIN;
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
    if (flen < sizeof(Kflo2Header)) { fprintf(stderr, "REFUSING: truncated header\n"); return 2; }
    Kflo2Header hdr;
    memcpy(&hdr, raw, sizeof(hdr));
    if (memcmp(hdr.magic, KFLO2_MAGIC, 4) != 0 || hdr.version != KFLO2_VERSION) {
        fprintf(stderr, "REFUSING: bad magic/version\n"); return 2;
    }
    uint8_t dig[32];
    sha256_bytes(raw + 64, flen - 64, dig);
    if (memcmp(dig, hdr.sha256, 32) != 0) {
        fprintf(stderr, "REFUSING: SHA-256 body hash mismatch (tamper detected)\n"); return 2;
    }
    const Kflo2BrickDesc *descs = (const Kflo2BrickDesc *)(raw + 64);
    const uint8_t *body = raw + 64 + (size_t)hdr.n_bricks * sizeof(Kflo2BrickDesc);

    int32_t signs[KFLO2_MAX_BRICKS];
    for (uint32_t b = 0; b < hdr.n_bricks; ++b) signs[b] = descs[b].sign;
    if (argc >= 5 && argv[4][0] != '\0') {
        const char *p = argv[4];
        for (uint32_t b = 0; b < hdr.n_bricks && *p; ++b) {
            signs[b] = (int32_t)strtol(p, (char **)&p, 10);
            if (*p == ',') ++p;
        }
    }

    size_t ilen = 0;
    uint8_t *in_raw = read_all(argv[2], &ilen);
    uint32_t H = hdr.hidden_dim, O = hdr.out_dim, R = hdr.rank;
    if (ilen != (size_t)3 * H * sizeof(int32_t)) {
        fprintf(stderr, "REFUSING: input_state.bin size mismatch\n"); return 2;
    }
    const int32_t *u_q24  = (const int32_t *)in_raw;
    const int32_t *mu_q24 = u_q24 + H;
    const int32_t *x_q24  = mu_q24 + H;

    int32_t *z_q24 = (int32_t *)malloc((size_t)H * sizeof(int32_t));
    normalize_q24_i32(u_q24, mu_q24, H, z_q24);

    int32_t *d_x = NULL, *d_A = NULL, *d_B = NULL, *d_out = NULL;
    int64_t *d_tmp_r = NULL, *d_accum = NULL;
    CUDA_OK(cudaMalloc(&d_x, (size_t)H * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_A, (size_t)H * R * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_B, (size_t)R * O * sizeof(int32_t)));
    CUDA_OK(cudaMalloc(&d_tmp_r, (size_t)R * sizeof(int64_t)));
    CUDA_OK(cudaMalloc(&d_accum, (size_t)O * sizeof(int64_t)));
    CUDA_OK(cudaMalloc(&d_out, (size_t)O * sizeof(int32_t)));

    CUDA_OK(cudaMemcpy(d_x, x_q24, (size_t)H * sizeof(int32_t), cudaMemcpyHostToDevice));
    CUDA_OK(cudaMemset(d_accum, 0, (size_t)O * sizeof(int64_t)));

    for (uint32_t b = 0; b < hdr.n_bricks; ++b) {
        const Kflo2BrickDesc *bd = &descs[b];
        const int32_t *keys = (const int32_t *)(body + bd->off_keys);
        const int32_t *taus = (const int32_t *)(body + bd->off_taus);
        int32_t margin_q24 = eval_brick_gate_q24(z_q24, keys, taus, bd->n_keys, H);
        int fired = (signs[b] != 0 && margin_q24 > 0);
        printf("  brick[%u] sign=%d margin_q24=%d fired=%d\n", b, signs[b], margin_q24, fired);
        if (!fired) continue;

        CUDA_OK(cudaMemcpy(d_A, body + bd->off_a, (size_t)H * R * sizeof(int32_t), cudaMemcpyHostToDevice));
        CUDA_OK(cudaMemcpy(d_B, body + bd->off_b, (size_t)R * O * sizeof(int32_t), cudaMemcpyHostToDevice));
        k_lora_stage1<<<(R + 63) / 64, 64>>>(d_x, d_A, d_tmp_r, H, R, bd->qa);
        k_lora_stage2_accum<<<(O + 255) / 256, 256>>>(
            d_tmp_r, d_B, d_accum, R, O, bd->scale_num, signs[b], bd->qb + (int)hdr.scale_shift
        );
    }
    k_clamp_out<<<(O + 255) / 256, 256>>>(d_accum, d_out, O);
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
    printf(" out[0..3]=[%d,%d,%d,%d]\n", out_q24[0], out_q24[1], out_q24[2], out_q24[3]);

    cudaFree(d_x); cudaFree(d_A); cudaFree(d_B); cudaFree(d_tmp_r); cudaFree(d_accum); cudaFree(d_out);
    free(out_q24); free(z_q24); free(in_raw); free(raw);
    return 0;
}
