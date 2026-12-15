/* Saiyuki: Journey West — aplicação da tradução PT-BR. Ver sy_ptbr.h. */
#include "sy_ptbr.h"

#include <stdlib.h>
#include <string.h>

/* ---- SHA-1 ------------------------------------------------------------- */
#define ROL(x, n) (((x) << (n)) | ((x) >> (32 - (n))))

static void sha1_block(SySha1* s, const uint8_t* p) {
    uint32_t w[80], a, b, c, d, e, t;
    int i;
    for (i = 0; i < 16; ++i)
        w[i] = (uint32_t)p[4 * i] << 24 | (uint32_t)p[4 * i + 1] << 16 | (uint32_t)p[4 * i + 2] << 8 | p[4 * i + 3];
    for (i = 16; i < 80; ++i) w[i] = ROL(w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16], 1);
    a = s->h[0]; b = s->h[1]; c = s->h[2]; d = s->h[3]; e = s->h[4];
    for (i = 0; i < 80; ++i) {
        uint32_t f, k;
        if (i < 20)      { f = (b & c) | (~b & d);           k = 0x5A827999u; }
        else if (i < 40) { f = b ^ c ^ d;                    k = 0x6ED9EBA1u; }
        else if (i < 60) { f = (b & c) | (b & d) | (c & d);  k = 0x8F1BBCDCu; }
        else             { f = b ^ c ^ d;                    k = 0xCA62C1D6u; }
        t = ROL(a, 5) + f + e + k + w[i];
        e = d; d = c; c = ROL(b, 30); b = a; a = t;
    }
    s->h[0] += a; s->h[1] += b; s->h[2] += c; s->h[3] += d; s->h[4] += e;
}

void sy_sha1_init(SySha1* s) {
    s->h[0] = 0x67452301u; s->h[1] = 0xEFCDAB89u; s->h[2] = 0x98BADCFEu;
    s->h[3] = 0x10325476u; s->h[4] = 0xC3D2E1F0u;
    s->len = 0; s->n = 0;
}

void sy_sha1_update(SySha1* s, const void* data, size_t n) {
    const uint8_t* p = (const uint8_t*)data;
    s->len += n;
    if (s->n) {
        size_t take = 64 - s->n < n ? 64 - s->n : n;
        memcpy(s->buf + s->n, p, take);
        s->n += take; p += take; n -= take;
        if (s->n < 64) return;
        sha1_block(s, s->buf);
        s->n = 0;
    }
    while (n >= 64) { sha1_block(s, p); p += 64; n -= 64; }
    memcpy(s->buf, p, n);
    s->n = n;
}

void sy_sha1_hex(SySha1* s, char out[41]) {
    static const char hx[] = "0123456789abcdef";
    uint64_t bits = s->len * 8;
    uint8_t pad = 0x80, z = 0, len[8];
    int i;
    sy_sha1_update(s, &pad, 1);
    while (s->n != 56) sy_sha1_update(s, &z, 1);
    for (i = 0; i < 8; ++i) len[i] = (uint8_t)(bits >> (56 - 8 * i));
    sy_sha1_update(s, len, 8);
    for (i = 0; i < 20; ++i) {
        uint8_t b = (uint8_t)(s->h[i / 4] >> (24 - 8 * (i % 4)));
        out[2 * i] = hx[b >> 4];
        out[2 * i + 1] = hx[b & 15];
    }
    out[40] = 0;
}

/* ---- PPF 3.0 ----------------------------------------------------------- */
typedef struct { unsigned long long off; const uint8_t* data; unsigned n; } Rec;

static int parse_ppf(const uint8_t* ppf, size_t len, Rec** out, size_t* count) {
    size_t p, cap = 0, k = 0;
    int undo;
    Rec* r = NULL;
    if (len < 60 || memcmp(ppf, "PPF30", 5) != 0 || ppf[5] != 2) return 0;
    undo = ppf[58];
    p = 60 + (ppf[57] ? 1024 : 0);
    while (p < len) {
        unsigned long long off = 0;
        unsigned n;
        int i;
        if (p + 9 > len) { free(r); return 0; }
        for (i = 7; i >= 0; --i) off = off << 8 | ppf[p + i];
        n = ppf[p + 8];
        p += 9;
        if (p + (size_t)n * (undo ? 2 : 1) > len || off + n > SY_DISC_SIZE) { free(r); return 0; }
        if (k == cap) {
            Rec* g;
            cap = cap ? cap * 2 : 4096;
            g = (Rec*)realloc(r, cap * sizeof(Rec));
            if (!g) { free(r); return 0; }
            r = g;
        }
        r[k].off = off; r[k].data = ppf + p; r[k].n = n;
        ++k;
        p += (size_t)n * (undo ? 2 : 1);
    }
    *out = r;
    *count = k;
    return 1;
}

static int rec_cmp(const void* a, const void* b) {
    const Rec* x = (const Rec*)a;
    const Rec* y = (const Rec*)b;
    return x->off < y->off ? -1 : x->off > y->off;
}

#define CHUNK (1u << 20)

SyResult sy_ptbr_apply(const uint8_t* ppf, size_t ppf_len, unsigned long long in_size, const SyIo* io) {
    Rec* recs = NULL;
    size_t nrec = 0, first = 0, i;
    uint8_t* buf;
    unsigned long long pos = 0;
    SySha1 sin, sout;
    char hin[41], hout[41];
    SyResult res = SY_OK;
    int last_pm = -1;

    if (in_size != SY_DISC_SIZE) return SY_WRONG_SIZE;
    if (!parse_ppf(ppf, ppf_len, &recs, &nrec)) return SY_BAD_PATCH;
    qsort(recs, nrec, sizeof(Rec), rec_cmp);
    buf = (uint8_t*)malloc(CHUNK);
    if (!buf) { free(recs); return SY_READ_ERROR; }
    sy_sha1_init(&sin);
    sy_sha1_init(&sout);

    while (pos < in_size) {
        size_t want = (size_t)(in_size - pos < CHUNK ? in_size - pos : CHUNK), got = 0;
        unsigned long long end;
        while (got < want) {
            long long r = io->read(io->in_ctx, buf + got, want - got);
            if (r <= 0) { res = SY_READ_ERROR; goto done; }
            got += (size_t)r;
        }
        sy_sha1_update(&sin, buf, want);
        end = pos + want;
        /* registros que tocam [pos, end): o PPF está em ordem, então avançamos */
        while (first < nrec && recs[first].off + recs[first].n <= pos) ++first;
        for (i = first; i < nrec && recs[i].off < end; ++i) {
            unsigned long long a = recs[i].off > pos ? recs[i].off : pos;
            unsigned long long b = recs[i].off + recs[i].n < end ? recs[i].off + recs[i].n : end;
            if (b > a) memcpy(buf + (a - pos), recs[i].data + (a - recs[i].off), (size_t)(b - a));
        }
        sy_sha1_update(&sout, buf, want);
        if (io->write(io->out_ctx, buf, want) != 0) { res = SY_WRITE_ERROR; goto done; }
        pos = end;
        if (io->progress) {
            int pm = (int)(pos * 1000 / in_size);
            if (pm != last_pm) {
                last_pm = pm;
                if (io->progress(io->progress_ctx, pm)) { res = SY_CANCELLED; goto done; }
            }
        }
    }
    sy_sha1_hex(&sin, hin);
    sy_sha1_hex(&sout, hout);
    if (strcmp(hin, SY_SHA1_PTBR) == 0) res = SY_ALREADY_PTBR;
    else if (strcmp(hin, SY_SHA1_USA) != 0) res = SY_WRONG_DISC;
    else if (strcmp(hout, SY_SHA1_PTBR) != 0) res = SY_RESULT_MISMATCH;
done:
    free(buf);
    free(recs);
    return res;
}

const char* sy_ptbr_cue_text(void) {
    return "FILE \"" SY_PTBR_BIN "\" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n";
}
