/* Kingfisher S283 KFLO v2: Zero-Float, Zero-libm, Cross-ISA Bit-Exact Multi-Brick Engine.
 *
 * Bridges Synapse-Git `.kfbrick` (L_router neural gate + multi-brick additive WC89 MLP adapters +
 * odd-symmetric negative memory sign in {-1, 0, +1}) directly into Kingfisher S283 integer-only
 * fixed-point arithmetic (identical on Linux x86-64 CPU, Linux CUDA GPU, and macOS Apple Silicon ARM64).
 *
 * ZERO floats (`float` / `double` / `libm`) appear anywhere in gate or matmul paths.
 */
#ifndef KFLO2_COMMON_H
#define KFLO2_COMMON_H

#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>

#define KFLO2_MAGIC         "KFL2"
#define KFLO2_VERSION       2u
#define KFLO2_MAX_BRICKS    16
#define KFLO2_MAX_KEYS      64
#define KFLO2_Q24_SHIFT     24
#define KFLO2_MAX_SCALE_NUM (1LL << 32)

typedef struct {
    char     magic[4];       /* "KFL2" */
    uint32_t version;        /* 2 */
    uint32_t n_bricks;
    uint32_t hidden_dim;     /* H (router state dim & adapter in/out base) */
    uint32_t out_dim;        /* O (adapter output dim, e.g., MLP intermediate or hidden) */
    uint32_t rank;           /* R (LoRA rank, e.g., 16) */
    uint32_t scale_shift;    /* global fixed-point scale shift (e.g., 20) */
    uint32_t in_dim;         /* I (adapter input dim: 0 => H; e.g. 9728 for down_proj) */
    uint8_t  sha256[32];     /* SHA-256 of header bytes [0..32) + payload bytes [64..EOF) */
} Kflo2Header;               /* 64 bytes */

typedef struct {
    uint32_t n_keys;         /* number of L_router centroid keys for this brick */
    int32_t  sign;           /* +1 = active, 0 = dormant, -1 = negative memory */
    int64_t  scale_num;      /* scale = scale_num / 2^scale_shift */
    int32_t  qa;             /* power-of-two quantization exponent for A (int32) */
    int32_t  qb;             /* power-of-two quantization exponent for B (int32) */
    uint64_t off_keys;       /* offset in body to int32[n_keys * H] (Q24 unit keys) */
    uint64_t off_taus;       /* offset in body to int32[n_keys] (Q24 thresholds) */
    uint64_t off_a;          /* offset in body to int32[I * R] */
    uint64_t off_b;          /* offset in body to int32[R * O] */
} Kflo2BrickDesc;            /* 56 bytes */

/* Pure-C SHA-256 (FIPS 180-4) — zero external dependencies across Linux/macOS/CUDA */
typedef struct {
    uint32_t state[8];
    uint64_t bitlen;
    uint8_t  data[64];
    size_t   datalen;
} Sha256Ctx;

static inline uint32_t sha256_rotr(uint32_t x, uint32_t n) { return (x >> n) | (x << (32 - n)); }

static void sha256_transform(Sha256Ctx *ctx, const uint8_t d[64]) {
    static const uint32_t k[64] = {
        0x428a2f98u,0x71374491u,0xb5c0fbcfu,0xe9b5dba5u,0x3956c25bu,0x59f111f1u,0x923f82a4u,0xab1c5ed5u,
        0xd807aa98u,0x12835b01u,0x243185beu,0x550c7dc3u,0x72be5d74u,0x80deb1feu,0x9bdc06a7u,0xc19bf174u,
        0xe49b69c1u,0xefbe4786u,0x0fc19dc6u,0x240ca1ccu,0x2de92c6fu,0x4a7484aau,0x5cb0a9dcu,0x76f988dau,
        0x983e5152u,0xa831c66du,0xb00327c8u,0xbf597fc7u,0xc6e00bf3u,0xd5a79147u,0x06ca6351u,0x14292967u,
        0x27b70a85u,0x2e1b2138u,0x4d2c6dfcu,0x53380d13u,0x650a7354u,0x766a0abbu,0x81c2c92eu,0x92722c85u,
        0xa2bfe8a1u,0xa81a664bu,0xc24b8b70u,0xc76c51a3u,0xd192e819u,0xd6990624u,0xf40e3585u,0x106aa070u,
        0x19a4c116u,0x1e376c08u,0x2748774cu,0x34b0bcb5u,0x391c0cb3u,0x4ed8aa4au,0x5b9cca4fu,0x682e6ff3u,
        0x748f82eeu,0x78a5636fu,0x84c87814u,0x8cc70208u,0x90befffau,0xa4506cebu,0xbef9a3f7u,0xc67178f2u
    };
    uint32_t m[64];
    for (int i = 0; i < 16; ++i)
        m[i] = ((uint32_t)d[i*4] << 24) | ((uint32_t)d[i*4+1] << 16) | ((uint32_t)d[i*4+2] << 8) | d[i*4+3];
    for (int i = 16; i < 64; ++i) {
        uint32_t s0 = sha256_rotr(m[i-15], 7) ^ sha256_rotr(m[i-15], 18) ^ (m[i-15] >> 3);
        uint32_t s1 = sha256_rotr(m[i-2], 17) ^ sha256_rotr(m[i-2], 19) ^ (m[i-2] >> 10);
        m[i] = m[i-16] + s0 + m[i-7] + s1;
    }
    uint32_t a=ctx->state[0], b=ctx->state[1], c=ctx->state[2], dd=ctx->state[3];
    uint32_t e=ctx->state[4], f=ctx->state[5], g=ctx->state[6], h=ctx->state[7];
    for (int i = 0; i < 64; ++i) {
        uint32_t S1 = sha256_rotr(e, 6) ^ sha256_rotr(e, 11) ^ sha256_rotr(e, 25);
        uint32_t ch = (e & f) ^ ((~e) & g);
        uint32_t t1 = h + S1 + ch + k[i] + m[i];
        uint32_t S0 = sha256_rotr(a, 2) ^ sha256_rotr(a, 13) ^ sha256_rotr(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t t2 = S0 + maj;
        h=g; g=f; f=e; e=dd+t1; dd=c; c=b; b=a; a=t1+t2;
    }
    ctx->state[0]+=a; ctx->state[1]+=b; ctx->state[2]+=c; ctx->state[3]+=dd;
    ctx->state[4]+=e; ctx->state[5]+=f; ctx->state[6]+=g; ctx->state[7]+=h;
}

static void sha256_init(Sha256Ctx *ctx) {
    ctx->datalen = 0; ctx->bitlen = 0;
    ctx->state[0]=0x6a09e667u; ctx->state[1]=0xbb67ae85u; ctx->state[2]=0x3c6ef372u; ctx->state[3]=0xa54ff53au;
    ctx->state[4]=0x510e527fu; ctx->state[5]=0x9b05688cu; ctx->state[6]=0x1f83d9abu; ctx->state[7]=0x5be0cd19u;
}

static void sha256_update(Sha256Ctx *ctx, const uint8_t *buf, size_t len) {
    for (size_t i = 0; i < len; ++i) {
        ctx->data[ctx->datalen++] = buf[i];
        if (ctx->datalen == 64) { sha256_transform(ctx, ctx->data); ctx->bitlen += 512; ctx->datalen = 0; }
    }
}

static void sha256_final(Sha256Ctx *ctx, uint8_t out[32]) {
    size_t i = ctx->datalen;
    ctx->data[i++] = 0x80;
    if (i > 56) { while (i < 64) ctx->data[i++] = 0; sha256_transform(ctx, ctx->data); i = 0; }
    while (i < 56) ctx->data[i++] = 0;
    ctx->bitlen += (uint64_t)ctx->datalen * 8ull;
    for (int j = 7; j >= 0; --j) ctx->data[56 + (7 - j)] = (uint8_t)(ctx->bitlen >> (j * 8));
    sha256_transform(ctx, ctx->data);
    for (int j = 0; j < 8; ++j) {
        out[j*4+0]=(uint8_t)(ctx->state[j]>>24); out[j*4+1]=(uint8_t)(ctx->state[j]>>16);
        out[j*4+2]=(uint8_t)(ctx->state[j]>>8);  out[j*4+3]=(uint8_t)(ctx->state[j]);
    }
}

static void sha256_bytes(const uint8_t *buf, size_t len, uint8_t out[32]) {
    Sha256Ctx ctx;
    sha256_init(&ctx);
    sha256_update(&ctx, buf, len);
    sha256_final(&ctx, out);
}

/* Authenticate BOTH header bytes [0..32) and payload [64..flen) AND bounds-check all descriptors! */
static int kflo2_verify_and_validate(const uint8_t *raw, size_t flen, Kflo2Header *hdr_out) {
    if (flen < sizeof(Kflo2Header)) return -1;
    Kflo2Header hdr;
    for (size_t i = 0; i < sizeof(Kflo2Header); ++i) ((uint8_t *)&hdr)[i] = raw[i];
    if (hdr.magic[0] != 'K' || hdr.magic[1] != 'F' || hdr.magic[2] != 'L' || hdr.magic[3] != '2' ||
        hdr.version != KFLO2_VERSION) return -2;
    Sha256Ctx ctx;
    uint8_t dig[32];
    sha256_init(&ctx);
    sha256_update(&ctx, raw, 32);
    sha256_update(&ctx, raw + 64, flen - 64);
    sha256_final(&ctx, dig);
    for (int i = 0; i < 32; ++i) {
        if (dig[i] != hdr.sha256[i]) return -3;
    }
    if (hdr.n_bricks == 0 || hdr.n_bricks > KFLO2_MAX_BRICKS) return -4;
    if (hdr.hidden_dim == 0 || hdr.out_dim == 0 || hdr.rank == 0 || hdr.scale_shift > 48u) return -5;
    uint64_t H = hdr.hidden_dim, I = (hdr.in_dim ? hdr.in_dim : hdr.hidden_dim), O = hdr.out_dim, R = hdr.rank;
    if (H > (1ull << 20) || I > (1ull << 20) || O > (1ull << 20) || R > 1024ull) return -5;
    uint64_t table_bytes = (uint64_t)hdr.n_bricks * (uint64_t)sizeof(Kflo2BrickDesc);
    if (64ull + table_bytes > (uint64_t)flen) return -6;
    uint64_t body_len = (uint64_t)flen - (64ull + table_bytes);
    const Kflo2BrickDesc *descs = (const Kflo2BrickDesc *)(raw + 64);
    for (uint32_t b = 0; b < hdr.n_bricks; ++b) {
        const Kflo2BrickDesc *bd = &descs[b];
        if (bd->n_keys == 0 || bd->n_keys > KFLO2_MAX_KEYS) return -7;
        if (bd->sign < -1 || bd->sign > 1) return -13;
        if (bd->qa < -32 || bd->qa > 48 || bd->qb < -32 || bd->qb > 48) return -14;
        if (bd->scale_num < -KFLO2_MAX_SCALE_NUM || bd->scale_num > KFLO2_MAX_SCALE_NUM) return -15;
        if ((bd->off_keys & 3ull) || (bd->off_taus & 3ull) || (bd->off_a & 3ull) || (bd->off_b & 3ull)) return -12;
        uint64_t sz_keys = (uint64_t)bd->n_keys * H * 4ull;
        uint64_t sz_taus = (uint64_t)bd->n_keys * 4ull;
        uint64_t sz_a    = I * R * 4ull;
        uint64_t sz_b    = R * O * 4ull;
        if (bd->off_keys > body_len || sz_keys > body_len - bd->off_keys) return -8;
        if (bd->off_taus > body_len || sz_taus > body_len - bd->off_taus) return -9;
        if (bd->off_a    > body_len || sz_a    > body_len - bd->off_a)    return -10;
        if (bd->off_b    > body_len || sz_b    > body_len - bd->off_b)    return -11;
    }
    *hdr_out = hdr;
    return 0;
}

/* Exact deterministic integer square root (floor(sqrt(x))) — ZERO float, ZERO libm */
#ifdef __CUDACC__
__host__ __device__
#endif
static inline uint64_t isqrt_u128(unsigned __int128 x) {
    if (x == 0) return 0;
    unsigned __int128 r = 0;
    unsigned __int128 bit = (unsigned __int128)1 << 126;
    while (bit > x) bit >>= 2;
    while (bit != 0) {
        if (x >= r + bit) { x -= r + bit; r = (r >> 1) + bit; }
        else { r >>= 1; }
        bit >>= 2;
    }
    return (uint64_t)r;
}

/* Overflow-safe symmetric saturating int64 addition clamped to [-INT64_MAX, +INT64_MAX].
 * Matches Rust saturating accumulation identically and preserves exact odd symmetry even under saturation.
 */
#ifdef __CUDACC__
__host__ __device__
#endif
static inline int64_t kflo2_sat_add_i64_sym(int64_t a, int64_t b) {
    __int128 s = (__int128)a + (__int128)b;
    if (s > (__int128)INT64_MAX) return INT64_MAX;
    if (s < -(__int128)INT64_MAX) return -INT64_MAX;
    return (int64_t)s;
}

/* Odd-symmetric round-to-nearest-ties-away-from-zero right shift on signed 128-bit integer.
 * Guarantees exact negative memory symmetry: shift(-v) == -shift(v) bit-for-bit, with symmetric
 * saturation to [-INT64_MAX, +INT64_MAX] and zero UB even at INT128_MIN!
 */
#ifdef __CUDACC__
__host__ __device__
#endif
static inline int64_t rshift_odd_i128(__int128 v, int sh) {
    if (v == 0) return 0;
    int neg = (v < 0);
    unsigned __int128 mag = neg ? ((unsigned __int128)0 - (unsigned __int128)v) : (unsigned __int128)v;
    if (sh <= 0) {
        int lsh = -sh;
        if (lsh >= 63 || mag > ((unsigned __int128)INT64_MAX >> lsh)) {
            return neg ? -INT64_MAX : INT64_MAX;
        }
        uint64_t q = (uint64_t)(mag << lsh);
        return neg ? -(int64_t)q : (int64_t)q;
    }
    if (sh >= 128) return 0;
    unsigned __int128 half = (unsigned __int128)1 << (sh - 1);
    unsigned __int128 q = (mag + half) >> sh;
    if (q > (unsigned __int128)INT64_MAX) return neg ? -INT64_MAX : INT64_MAX;
    return neg ? -(int64_t)q : (int64_t)q;
}

/* Overflow-free exact 192-bit multiply (acc * scale_num * sign) + odd-symmetric right shift.
 * Eliminates __int128 multiplication overflow for ALL validated descriptors (|scale_num| <= 2^32).
 */
#ifdef __CUDACC__
__host__ __device__
#endif
static inline int64_t mul_rshift_odd_i128(__int128 acc, int64_t scale_num, int32_t sign, int sh) {
    if (acc == 0 || scale_num == 0 || sign == 0) return 0;
    int neg = ((acc < 0) ^ (scale_num < 0) ^ (sign < 0));
    unsigned __int128 ma = (acc < 0) ? ((unsigned __int128)0 - (unsigned __int128)acc) : (unsigned __int128)acc;
    uint64_t ms = (scale_num < 0) ? ((uint64_t)(-(scale_num + 1)) + 1ull) : (uint64_t)scale_num;
    uint64_t a_lo = (uint64_t)ma;
    uint64_t a_hi = (uint64_t)(ma >> 64);
    unsigned __int128 p0 = (unsigned __int128)a_lo * (unsigned __int128)ms;
    unsigned __int128 p1 = (unsigned __int128)a_hi * (unsigned __int128)ms + (p0 >> 64);
    unsigned __int128 lo128 = ((unsigned __int128)(uint64_t)p1 << 64) | (unsigned __int128)(uint64_t)p0;
    uint64_t hi64 = (uint64_t)(p1 >> 64);
    if (sh <= 0) {
        int lsh = -sh;
        if (hi64 != 0 || lsh >= 63 || lo128 > ((unsigned __int128)INT64_MAX >> lsh)) {
            return neg ? -INT64_MAX : INT64_MAX;
        }
        uint64_t q = (uint64_t)(lo128 << lsh);
        return neg ? -(int64_t)q : (int64_t)q;
    }
    if (sh >= 192) return 0;
    if (sh <= 128) {
        unsigned __int128 half = (unsigned __int128)1 << (sh - 1);
        unsigned __int128 old_lo = lo128;
        lo128 += half;
        if (lo128 < old_lo) hi64 += 1ull;
    } else {
        hi64 += (1ull << (sh - 129));
    }
    uint64_t q_u64 = 0;
    if (sh < 64) {
        if ((hi64 >> sh) != 0) return neg ? -INT64_MAX : INT64_MAX;
        unsigned __int128 q128 = (lo128 >> sh) | ((unsigned __int128)hi64 << (128 - sh));
        if (q128 > (unsigned __int128)INT64_MAX) return neg ? -INT64_MAX : INT64_MAX;
        q_u64 = (uint64_t)q128;
    } else if (sh < 128) {
        unsigned __int128 q128 = (lo128 >> sh) | ((unsigned __int128)hi64 << (128 - sh));
        if (q128 > (unsigned __int128)INT64_MAX) return neg ? -INT64_MAX : INT64_MAX;
        q_u64 = (uint64_t)q128;
    } else {
        q_u64 = hi64 >> (sh - 128);
        if (q_u64 > (uint64_t)INT64_MAX) return neg ? -INT64_MAX : INT64_MAX;
    }
    return neg ? -(int64_t)q_u64 : (int64_t)q_u64;
}

/* Strict CSV parser for sign overrides: rejects non-numeric/trailing junk or values outside {-1, 0, +1}. */
static inline int kflo2_parse_sign_csv(const char *csv, uint32_t n_bricks, int32_t *signs) {
    const char *p = csv;
    uint32_t b = 0;
    while (*p != '\0') {
        if (b >= n_bricks) return -1;
        char *end = NULL;
        long sv = strtol(p, &end, 10);
        if (end == p || sv < -1 || sv > 1) return -2;
        signs[b++] = (int32_t)sv;
        p = end;
        if (*p == ',') {
            ++p;
            if (*p == '\0') return -3; /* trailing comma rejected */
        } else if (*p != '\0') {
            return -4; /* trailing non-separator junk rejected */
        }
    }
    return 0;
}

/* Pure-integer dynamic input exponent `x_shift` (0 FP ops: max-abs + clz64 bit-scan).
 * Maps arbitrary Q24 int64_t activations (including 0xffffffff and INT64_MAX/INT64_MIN)
 * into int32_t within +-2^30 after odd-symmetric rounding without int32 wrap (`qx = 24 - x_shift`).
 */
#ifdef __CUDACC__
__host__ __device__
#endif
static inline int clz_u64_int(uint64_t x) {
    if (x == 0) return 64;
#ifdef __CUDA_ARCH__
    return __clzll((long long)x);
#else
    return __builtin_clzll(x);
#endif
}

#ifdef __CUDACC__
__host__ __device__
#endif
static inline int kflo2_compute_x_shift_i64(const int64_t *x_q24_i64, uint32_t I) {
    uint64_t max_abs = 0;
    for (uint32_t i = 0; i < I; ++i) {
        int64_t v = x_q24_i64[i];
        uint64_t av = (v < 0) ? ((uint64_t)(-(v + 1)) + 1ull) : (uint64_t)v;
        if (av > max_abs) max_abs = av;
    }
    if (max_abs <= (1ull << 29)) return 0;
    int msb = 63 - clz_u64_int(max_abs);
    return msb - 29;
}

#ifdef __CUDACC__
__host__ __device__
#endif
static inline void kflo2_rescale_x_i64(const int64_t *x_q24_i64, uint32_t I, int x_shift, int32_t *x_out_i32) {
    for (uint32_t i = 0; i < I; ++i) {
        x_out_i32[i] = (int32_t)rshift_odd_i128((__int128)x_q24_i64[i], x_shift);
    }
}

/* Pure shift-subtract unsigned 128/64 division — avoids nvcc MUFU.RCP/FMUL FP division helpers! */
#ifdef __CUDACC__
__host__ __device__
#endif
static inline uint64_t udiv_u128_u64(unsigned __int128 num, uint64_t den) {
    unsigned __int128 q = 0, r = 0;
    for (int bit = 127; bit >= 0; --bit) {
        r = (r << 1) | ((num >> bit) & (unsigned __int128)1);
        if (r >= (unsigned __int128)den) {
            r -= (unsigned __int128)den;
            q |= ((unsigned __int128)1 << bit);
        }
    }
    return (uint64_t)q;
}

/* Integer Q24 L_router neural gate check:
 * Given centered router activation z_q24 (int32[H], already centered & Q24 unit-normalized via integer isqrt),
 * evaluates margin_q24 = max_k (round((z_q24 · key_k_q24) / 2^24) - tau_k_q24).
 */
#ifdef __CUDACC__
__host__ __device__
#endif
static inline void normalize_q24_i32(const int32_t *u_q24, const int32_t *mu_q24, uint32_t H, int32_t *z_out_q24) {
    unsigned __int128 norm_sq = 0;
    for (uint32_t i = 0; i < H; ++i) {
        int64_t d = (int64_t)u_q24[i] - (int64_t)mu_q24[i];
        uint64_t ad = (d < 0) ? (uint64_t)(-d) : (uint64_t)d;
        norm_sq += (unsigned __int128)ad * (unsigned __int128)ad;
    }
    uint64_t norm = isqrt_u128(norm_sq);
    if (norm == 0) {
        for (uint32_t i = 0; i < H; ++i) z_out_q24[i] = 0;
        return;
    }
    for (uint32_t i = 0; i < H; ++i) {
        int64_t d = (int64_t)u_q24[i] - (int64_t)mu_q24[i];
        int neg = (d < 0);
        uint64_t ad = neg ? (uint64_t)(-d) : (uint64_t)d;
        unsigned __int128 num = ((unsigned __int128)ad << KFLO2_Q24_SHIFT) + (unsigned __int128)(norm >> 1);
        uint64_t q = udiv_u128_u64(num, norm);
        z_out_q24[i] = neg ? -(int32_t)q : (int32_t)q;
    }
}

#ifdef __CUDACC__
__host__ __device__
#endif
static inline int32_t eval_brick_gate_q24(
    const int32_t *z_q24,
    const int32_t *keys_q24,
    const int32_t *taus_q24,
    uint32_t n_keys,
    uint32_t H
) {
    int64_t max_margin = -INT64_MAX;
    for (uint32_t k = 0; k < n_keys; ++k) {
        const int32_t *row = keys_q24 + (size_t)k * H;
        __int128 dot = 0;
        for (uint32_t i = 0; i < H; ++i) {
            dot += (__int128)z_q24[i] * (__int128)row[i];
        }
        int64_t sim_q24 = rshift_odd_i128(dot, KFLO2_Q24_SHIFT);
        int64_t margin = kflo2_sat_add_i64_sym(sim_q24, -(int64_t)taus_q24[k]);
        if (margin > max_margin) max_margin = margin;
    }
    if (max_margin > INT32_MAX) return INT32_MAX;
    if (max_margin < -INT32_MAX) return -INT32_MAX;
    return (int32_t)max_margin;
}

#endif /* KFLO2_COMMON_H */
