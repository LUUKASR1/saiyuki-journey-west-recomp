/* saiyuki_remaster.c -- Saiyuki: Journey West remaster plugins.
 *
 * saiyuki.widescreen: wide host display. The aspect choice ("aspect" option of
 * the feature) is applied by the mod runtime right after this callback; with no
 * saved choice the feature defaults to 16:9 here. World geometry widens through
 * the framework's GTE squash; HUD/menu sprites follow game.toml [widescreen].
 *
 * saiyuki.fps60: a true in-between image for every 30 Hz game frame.
 *   The game builds ordering table N+1 while image N is on screen and draws it
 *   right after GsSwapDispBuff, inside GsDrawOt (0x800A8D48). At that entry the
 *   pair (N on screen, N+1 complete in RAM) exists without added latency.
 *   Saiyuki's projection is orthographic (GTE rotation row 3 is zero, TRZ == H),
 *   so a world vertex reaches the screen as R*v + TR: a camera pan moves every
 *   world primitive by exactly the change of TR (0x800E4F40/44). The in-between
 *   is packet list N+1 with every world-layer primitive (GsOT at point 5) moved
 *   halfway back to where it was in N: matched primitive by primitive, so
 *   walking units interpolate too, and the camera change for anything new.
 *   Backdrop, HUD and menus stay where the game put them.
 *   Rendered host-only into the presentation target (no guest state touched)
 *   and shown by the presenter in place of the repeated native image. Any
 *   unsupported command, rotation/zoom change or camera cut keeps native 30.
 *
 * saiyuki.hud: in a wide view the battle HUD follows the screen edges.
 *   At GsDrawOt entry the screen-space packets of the main list (everything
 *   outside the world GsOT) are grouped by touching bounding boxes; a panel or
 *   menu group that sits on the right of the 4:3 frame is anchored to the
 *   right edge, one on the left to the left edge, through the framework's
 *   packet-guarded psx_mod_anchor_hud_primitive. Centred boxes, small pieces
 *   (unit markers, damage numbers) and the world stay where the game put
 *   them. The 60 FPS in-between draws anchored packets with the same shift. */
#include "mod_plugins.h"
#include "cpu_state.h"
#include "gpu.h"
#include "pgxp.h"
#include "presentation_gpu.h"
#include "gpu_render.h"
#include "gpu_gl_renderer.h"
#include "host_overlay.h"
#include "../psxrecomp/runtime/src/gpu_uv.h"

#if defined(__has_include)
#if __has_include("recomp_ui_psx_menu.h") && __has_include("psx_menu_host.h")
#include "psx_menu_host.h"
#include "recomp_ui_psx_menu.h"
#define SY_HAVE_MENU 1
#endif
#endif

#include <math.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern uint8_t *g_psx_ram;

static void saiyuki_widescreen_activate(void) {
    (void)psx_mod_set_fixed_display_aspect(16u, 9u);
}

/* ---- guest layout (SLUS-01381) ------------------------------------------ */
enum {
    SY_GSDRAWOT = 0x800A8D48u,     /* GsDrawOt(GsOT *) */
    SY_OT_MAIN = 0x80133188u,      /* GsOT[2], stride 20 */
    SY_OT_WORLD = 0x801331E8u,     /* depth-sorted world GsOT[2] (point 5) */
    SY_CAMERA = 0x800E4F2Cu        /* MATRIX: m[3][3] (18 bytes), pad, t[3] */
};
/* Separate from the address enum above, whose type is unsigned. */
#define SY_MAX_TRIS 16384
#define SY_MAX_MATS 4096
#define SY_MAX_NODES 24000
#define SY_MAX_CUT 48              /* larger pans are cuts: keep native */

static inline uint32_t sy_w(uint32_t a) {
    uint32_t v;
    memcpy(&v, g_psx_ram + (a & 0x1FFFFCu), 4);
    return v;
}

/* ---- in-between builder -------------------------------------------------- */
typedef struct SyState {
    uint32_t texpage;              /* E1 bits 0..13 */
    uint32_t twin;                 /* E2 bits 0..19 */
    int area[4];                   /* E3/E4 inclusive VRAM rect */
    int ofs_x, ofs_y;              /* E5 */
    int mask_set, mask_check;      /* E6 */
} SyState;

typedef struct SyView {
    int base_x, base_y;            /* VRAM origin of the buffer being drawn */
    int out_x, out_y, out_w, out_h;/* output rectangle in the private target */
    int wide_off, native_w;        /* native-wide centring offset, 320 */
    uint32_t world_lo, world_hi;   /* world GsOT tag range */
    uint64_t texture;              /* retained VRAM version */
    int filter;
} SyView;

static PsxPresentationTriangle s_tris[SY_MAX_TRIS];
static PsxPresentationMaterial s_mats[SY_MAX_MATS];
static uint32_t s_ntri, s_nmat;
static int s_fail;
/* Screen motion N -> N+1 of each triangle (0 for HUD, menus, backdrop). The
 * in-between at alpha draws it at its N+1 place minus (1 - alpha) * motion. */
static float s_tri_m[SY_MAX_TRIS][2];
static float s_emit_mx, s_emit_my;

/* ---- per-primitive motion ------------------------------------------------
 * Units are sprites assembled from many small textured quads in the world
 * layer. Every world primitive of frame N+1 is matched to the primitive of
 * frame N with the same look (command, texture page, CLUT, UVs or colour) that
 * needs the least motion relative to the camera, and is drawn halfway. A piece
 * A unit moves as one block: its pieces are packets allocated one after the
 * other with the same CLUT, and the unit takes the motion most of its pieces
 * agree on. On an animation step (pieces change look, so few match) it keeps
 * the motion it had in the previous frame; otherwise it follows the camera,
 * like anything else left unmatched. */
#define SY_MAX_RECS 8192
#define SY_MAX_MOVE 8              /* px per game frame, relative to camera */
#define SY_HASH 4096

typedef struct SyRec {
    uint32_t key, addr;
    uint16_t clut, tpage, bytes;
    uint8_t n, tex, matched, has_v;
    int16_t x[4], y[4];
    int16_t mx, my;                /* screen motion from N to N+1 */
    int16_t vx, vy;                /* unit motion relative to the camera */
} SyRec;

static SyRec s_rec[2][SY_MAX_RECS];
static uint32_t s_nrec[2];
static int s_cur;                  /* s_rec[s_cur] = frame being built */
static int s_prev_ok;              /* s_rec[s_cur ^ 1] holds frame N */
static int s_rec_over;
static int s_collect;              /* 1: first walk, records only */
static uint32_t s_tag_addr, s_tag_bytes; /* packet being walked */
static uint32_t s_apply_i;         /* second walk: next record */
static int32_t s_hash_head[SY_HASH];
static int32_t s_hash_next[SY_MAX_RECS];

static uint32_t sy_hash_step(uint32_t h, uint32_t v) {
    h ^= v;
    return h * 16777619u;
}

/* First walk: note one world primitive. Second walk: its in-between shift. */
static void sy_world_rec(uint32_t key, int tex,
                         uint16_t clut, uint16_t tpage, int n,
                         const int *ix, const int *iy, double *dx, double *dy) {
    if (s_collect) {
        if (s_nrec[s_cur] >= SY_MAX_RECS) { s_rec_over = 1; return; }
        SyRec *r = &s_rec[s_cur][s_nrec[s_cur]++];
        memset(r, 0, sizeof *r);
        r->key = key; r->addr = s_tag_addr; r->bytes = (uint16_t)s_tag_bytes;
        r->clut = clut; r->tpage = tpage; r->tex = (uint8_t)tex; r->n = (uint8_t)n;
        for (int i = 0; i < n; ++i) { r->x[i] = (int16_t)ix[i]; r->y[i] = (int16_t)iy[i]; }
        return;
    }
    if (s_apply_i >= s_nrec[s_cur]) { s_fail = 1; *dx = *dy = 0; return; }
    const SyRec *r = &s_rec[s_cur][s_apply_i++];
    *dx = -0.5 * r->mx;
    *dy = -0.5 * r->my;
    s_emit_mx = r->mx;
    s_emit_my = r->my;
}


/* Matches frame N+1 against frame N. cam = camera motion of world points from
 * N to N+1. Returns how many primitives moved relative to the camera. */
static int sy_match(int cam_x, int cam_y) {
    SyRec *cur = s_rec[s_cur], *prev = s_rec[s_cur ^ 1];
    const uint32_t nc = s_nrec[s_cur], np = s_prev_ok ? s_nrec[s_cur ^ 1] : 0;
    for (int i = 0; i < SY_HASH; ++i) s_hash_head[i] = -1;
    for (uint32_t j = 0; j < np; ++j) {
        const uint32_t b = prev[j].key & (SY_HASH - 1);
        s_hash_next[j] = s_hash_head[b];
        s_hash_head[b] = (int32_t)j;
    }
    for (uint32_t i = 0; i < nc; ++i) {
        SyRec *c = &cur[i];
        c->mx = (int16_t)cam_x; c->my = (int16_t)cam_y; c->matched = 0;
        int best = 1 << 30;
        for (int32_t j = s_hash_head[c->key & (SY_HASH - 1)]; j >= 0; j = s_hash_next[j]) {
            const SyRec *p = &prev[j];
            if (p->key != c->key || p->n != c->n) continue;
            const int dx = c->x[0] - p->x[0], dy = c->y[0] - p->y[0];
            int rigid = 1;
            for (int k = 1; k < c->n && rigid; ++k)
                rigid = abs(c->x[k] - p->x[k] - dx) <= 1 && abs(c->y[k] - p->y[k] - dy) <= 1;
            if (!rigid) continue;
            const int rx = dx - cam_x, ry = dy - cam_y;
            if (abs(rx) > SY_MAX_MOVE || abs(ry) > SY_MAX_MOVE) continue;
            const int cost = abs(rx) + abs(ry);
            if (cost < best) { best = cost; c->mx = (int16_t)dx; c->my = (int16_t)dy; c->matched = 1; }
        }
    }
    /* Units move as one block. */
    uint32_t g0 = 0;
    for (uint32_t i = 1; i <= nc; ++i) {
        const int split = i == nc || !cur[i].tex || !cur[i - 1].tex ||
            cur[i].clut != cur[i - 1].clut || cur[i].tpage != cur[i - 1].tpage ||
            (cur[i].addr != cur[i - 1].addr &&
             cur[i].addr + cur[i].bytes != cur[i - 1].addr &&
             cur[i - 1].addr + cur[i - 1].bytes != cur[i].addr);
        if (!split) continue;
        const uint32_t n = i - g0;
        if (n > 1 && cur[g0].tex) {
            /* Motion most pieces agree on (exactly). */
            int bx = 0, by = 0;
            uint32_t bc = 0;
            for (uint32_t k = g0; k < i && bc * 2 <= n; ++k) {
                if (!cur[k].matched) continue;
                uint32_t c = 0;
                for (uint32_t q = k; q < i; ++q)
                    c += cur[q].matched && cur[q].mx == cur[k].mx && cur[q].my == cur[k].my;
                if (c > bc) { bc = c; bx = cur[k].mx; by = cur[k].my; }
            }
            int has_v = 0;
            if (bc * 2 > n) {
                has_v = 1;
            } else {
                /* Animation step: the motion this unit had last frame. */
                int bd = 33;
                for (uint32_t j = 0; j < np; ++j) {
                    const SyRec *p = &prev[j];
                    if (!p->has_v || !p->tex || p->clut != cur[g0].clut || p->tpage != cur[g0].tpage)
                        continue;
                    const int d = abs(p->x[0] + p->vx + cam_x - cur[g0].x[0]) +
                                  abs(p->y[0] + p->vy + cam_y - cur[g0].y[0]);
                    if (d < bd) { bd = d; bx = p->vx + cam_x; by = p->vy + cam_y; }
                }
                if (bd > 32) { bx = cam_x; by = cam_y; }
            }
            for (uint32_t k = g0; k < i; ++k) {
                cur[k].mx = (int16_t)bx; cur[k].my = (int16_t)by;
                cur[k].has_v = (uint8_t)has_v;
                cur[k].vx = (int16_t)(bx - cam_x); cur[k].vy = (int16_t)(by - cam_y);
            }
        } else if (cur[g0].tex && cur[g0].matched) {
            cur[g0].has_v = 1;
            cur[g0].vx = (int16_t)(cur[g0].mx - cam_x); cur[g0].vy = (int16_t)(cur[g0].my - cam_y);
        }
        g0 = i;
    }
    int moved = 0;
    for (uint32_t i = 0; i < nc; ++i)
        if (cur[i].mx != cam_x || cur[i].my != cam_y) ++moved;
    return moved;
}

static struct {
    int valid;
    int16_t m[9];
    int32_t t[3];
} s_prev_cam;

/* Prepared in-between: written on the emulation thread after the synchronous
 * render, read by the provider on the GL owner. */
static _Atomic int s_ready;
static int s_ready_x, s_ready_y, s_ready_w, s_ready_h;
static int s_enabled;

static uint32_t sy_material(const PsxPresentationMaterial *m) {
    for (uint32_t i = s_nmat; i > 0 && i + 64 > s_nmat; --i)
        if (!memcmp(&s_mats[i - 1], m, sizeof *m)) return i - 1;
    if (s_nmat >= SY_MAX_MATS) { s_fail = 1; return 0; }
    s_mats[s_nmat] = *m;
    return s_nmat++;
}

static void sy_clip(const SyView *v, const SyState *st, int16_t clip[4]) {
    int x0 = st->area[0], y0 = st->area[1], x1 = st->area[2], y1 = st->area[3];
    const int full = x0 <= v->base_x && x1 >= v->base_x + v->native_w - 1;
    x0 = full ? v->out_x : v->out_x + v->wide_off + (x0 - v->base_x);
    x1 = full ? v->out_x + v->out_w - 1 : v->out_x + v->wide_off + (x1 - v->base_x);
    y0 = v->out_y + (y0 - v->base_y);
    y1 = v->out_y + (y1 - v->base_y);
    if (x0 < v->out_x) x0 = v->out_x;
    if (y0 < v->out_y) y0 = v->out_y;
    if (x1 > v->out_x + v->out_w - 1) x1 = v->out_x + v->out_w - 1;
    if (y1 > v->out_y + v->out_h - 1) y1 = v->out_y + v->out_h - 1;
    clip[0] = (int16_t)x0; clip[1] = (int16_t)y0;
    clip[2] = (int16_t)x1; clip[3] = (int16_t)y1;
}

static double s_hud_dx;            /* HUD edge shift of the packet being emitted */
/* saiyuki.hudsmooth: screen-space packets (HUD, menus, dialogue) are drawn
 * with edge-directed xBR sampling instead of point sampling. */
static int s_hud_smooth;
static int s_mat_smooth;
static int s_light;        /* saiyuki.light: tag world packets as lit scenery */
static unsigned s_light_tagged;   /* sy_packet: current packet is smoothed 2D art */

/* Packet coordinates (pre-offset) to output coordinates. */
static inline double sy_x(const SyView *v, const SyState *st, double x) {
    return v->out_x + v->wide_off + s_hud_dx + (x + st->ofs_x - v->base_x);
}
static inline double sy_y(const SyView *v, const SyState *st, double y) {
    return v->out_y + (y + st->ofs_y - v->base_y);
}

static void sy_emit(const SyView *v, const PsxPresentationMaterial *m,
                    const double xs[3], const double ys[3],
                    const float us[3], const float vs[3], const uint32_t cs[3]) {
    if (s_ntri >= SY_MAX_TRIS) { s_fail = 1; return; }
    PsxPresentationTriangle *t = &s_tris[s_ntri];
    t->identity = s_ntri;
    t->resource = sy_material(m);
    t->flags = 4u; /* PSX_PRESENTATION_AFFINE_UV */
    for (int i = 0; i < 3; ++i) {
        PsxPresentationDrawVertex *o = &t->vertices[i];
        o->x = xs[i]; o->y = ys[i]; o->reciprocal_z = 1.0;
        o->uv[0] = us[i]; o->uv[1] = vs[i];
        o->color[0] = (float)(cs[i] & 0xFF) / 255.0f;
        o->color[1] = (float)((cs[i] >> 8) & 0xFF) / 255.0f;
        o->color[2] = (float)((cs[i] >> 16) & 0xFF) / 255.0f;
        o->color[3] = 1.0f;
    }
    (void)v;
    s_tri_m[s_ntri][0] = s_emit_mx;
    s_tri_m[s_ntri][1] = s_emit_my;
    ++s_ntri;
}

static void sy_base_material(const SyView *v, const SyState *st,
                             PsxPresentationMaterial *m) {
    memset(m, 0, sizeof *m);
    m->semi = -1;
    if (st->mask_set) m->flags |= 4u;   /* MASK_SET */
    if (st->mask_check) m->flags |= 8u; /* MASK_CHECK */
    sy_clip(v, st, m->clip);
    m->uv_limits[2] = m->uv_limits[3] = 255;
}

/* One vertex word: precise position when PGXP tracked the packet word.
 * Returns 1 for a tracked vertex. */
static int sy_vertex(uint32_t addr, double *x, double *y) {
    const uint32_t word = sy_w(addr);
    const int32_t ix = ((int32_t)(word << 21)) >> 21;
    const int32_t iy = ((int32_t)((word >> 16) << 21)) >> 21;
    int32_t x16, y16;
    uint16_t sz;
    if (pgxp_active() &&
        pgxp_get_precise_vertex(addr, word, ix, iy, &x16, &y16, &sz) > 0) {
        *x = x16 / 65536.0; *y = y16 / 65536.0;
        return 1;
    }
    *x = ix; *y = iy;
    return 0;
}

static int sy_is_backdrop(const SyView *v, const SyState *st,
                          const double *xs, const double *ys, int n) {
    double minx = xs[0], maxx = xs[0], miny = ys[0], maxy = ys[0];
    for (int i = 1; i < n; ++i) {
        if (xs[i] < minx) minx = xs[i]; if (xs[i] > maxx) maxx = xs[i];
        if (ys[i] < miny) miny = ys[i]; if (ys[i] > maxy) maxy = ys[i];
    }
    const double left = minx + st->ofs_x - v->base_x, right = maxx + st->ofs_x - v->base_x;
    return left <= 24 && right >= v->native_w - 24 && maxy - miny >= 64;
}

static void sy_polygon(const SyView *v, SyState *st, uint32_t a, int world) {
    const uint32_t cmd = sy_w(a);
    const uint32_t op = cmd >> 24;
    const int quad = (op & 8) != 0, tex = (op & 4) != 0, shaded = (op & 0x10) != 0;
    const int semi = (op & 2) != 0, raw = tex && (op & 1);
    const int n = quad ? 4 : 3;
    double xs[4], ys[4];
    uint32_t cs[4];
    int us[4] = {0}, vs[4] = {0};
    uint16_t clut = 0, tpage = (uint16_t)st->texpage;
    uint32_t p = a;
    int tracked = 1;
    for (int i = 0; i < n; ++i) {
        cs[i] = (i == 0 || !shaded) ? (cmd & 0xFFFFFFu) : (sy_w(p) & 0xFFFFFFu);
        if (i > 0 && shaded) p += 4;
        if (i == 0) p += 4;
        tracked &= sy_vertex(p, &xs[i], &ys[i]);
        p += 4;
        if (tex) {
            const uint32_t uvw = sy_w(p);
            us[i] = uvw & 0xFF; vs[i] = (uvw >> 8) & 0xFF;
            if (i == 0) clut = (uint16_t)(uvw >> 16);
            if (i == 1) tpage = (uint16_t)(uvw >> 16);
            p += 4;
        }
    }
    if (tex) st->texpage = (st->texpage & ~0x9FFu) | (tpage & 0x9FFu);
    if (!shaded) for (int i = 1; i < n; ++i) cs[i] = cs[0];
    if (raw) for (int i = 0; i < n; ++i) cs[i] = 0x808080u;

    const int backdrop = !tex && sy_is_backdrop(v, st, xs, ys, n);
    double dx = 0, dy = 0;
    if (world && !backdrop) {
        int ix[4], iy[4];
        uint32_t key = sy_hash_step(2166136261u, cmd >> 24);
        for (int i = 0; i < n; ++i) {
            ix[i] = (int)floor(xs[i]); iy[i] = (int)floor(ys[i]);
            key = sy_hash_step(key, tex ? (uint32_t)(us[i] | (vs[i] << 8)) : cs[i]);
        }
        if (tex) key = sy_hash_step(key, (uint32_t)clut | ((uint32_t)tpage << 16));
        if (!tex && !shaded) key = sy_hash_step(key, cmd & 0xFFFFFFu);
        sy_world_rec(key, tex, clut, tpage, n, ix, iy, &dx, &dy);
    }
    if (s_collect) return;
    double ox[4], oy[4];
    for (int i = 0; i < n; ++i) {
        ox[i] = sy_x(v, st, xs[i] + dx);
        oy[i] = sy_y(v, st, ys[i] + dy);
    }
    if (v->wide_off > 0 && backdrop) {
        /* As native-wide's nw_backdrop: stretch the screen-sized fill. */
        const double c = v->out_x + v->wide_off + v->native_w / 2.0;
        const double k = (double)(v->native_w + 2 * v->wide_off) / v->native_w;
        for (int i = 0; i < n; ++i) ox[i] = c + (ox[i] - c) * k;
    }

    PsxPresentationMaterial m;
    sy_base_material(v, st, &m);
    const uint32_t page = tex ? tpage : st->texpage;
    if (semi) m.semi = (int16_t)((page >> 5) & 3);
    if (((st->texpage >> 9) & 1) && (shaded || (tex && !raw))) m.flags |= 16u; /* DITHER */
    static const int tri_idx[2][3] = { {0, 1, 2}, {1, 2, 3} };
    for (int t = 0; t < (quad ? 2 : 1); ++t) {
        double tx[3], ty[3];
        float fu[3] = {0}, fv[3] = {0};
        uint32_t tc[3];
        int ix[3], iy[3], iu[3], iv[3];
        for (int k = 0; k < 3; ++k) {
            const int j = tri_idx[t][k];
            tx[k] = ox[j]; ty[k] = oy[j]; tc[k] = cs[j];
            ix[k] = (int)floor(xs[j]); iy[k] = (int)floor(ys[j]);
            iu[k] = us[j]; iv[k] = vs[j];
        }
        if (tex) {
            int lim[4];
            psx_uv_tri_center_sample(ix, iy, iu, iv, 0, lim);
            m.flags |= 1u; /* TEXTURED */
            if (raw) m.flags |= 2u;
            m.texture_version = v->texture;
            m.texpage = (uint16_t)(page & 0x1FFu);
            m.clut_x = (uint16_t)((clut & 0x3Fu) * 16u);
            m.clut_y = (uint16_t)((clut >> 6) & 0x1FFu);
            m.texture_window = st->twin;
            for (int k = 0; k < 4; ++k) m.uv_limits[k] = (uint16_t)lim[k];
            /* As the native path: mode 2 (stable) filters PGXP-tracked geometry
             * sprite pieces placed by the CPU keep exact texels. */
            m.filter = (uint8_t)(s_mat_smooth ? 3 : v->filter == 2 && !tracked ? 0 : v->filter);
            for (int k = 0; k < 3; ++k) { fu[k] = (float)iu[k]; fv[k] = (float)iv[k]; }
        }
        sy_emit(v, &m, tx, ty, fu, fv, tc);
    }
}

static void sy_rect(const SyView *v, SyState *st, uint32_t a, int world) {
    const uint32_t cmd = sy_w(a);
    const uint32_t op = cmd >> 24;
    const int tex = (op & 4) != 0, semi = (op & 2) != 0, raw = tex && (op & 1);
    uint32_t p = a + 4;
    /* Sprites are 2D: integer positions, as the native path draws them. */
    const double x = (double)(((int32_t)(sy_w(p) << 21)) >> 21);
    const double y = (double)(((int32_t)((sy_w(p) >> 16) << 21)) >> 21);
    p += 4;
    int u0 = 0, v0 = 0;
    uint16_t clut = 0;
    if (tex) {
        const uint32_t uvw = sy_w(p);
        u0 = uvw & 0xFF; v0 = (uvw >> 8) & 0xFF; clut = (uint16_t)(uvw >> 16);
        p += 4;
    }
    int w, h;
    switch ((op >> 3) & 3) {
    case 0: { const uint32_t s = sy_w(p); w = s & 0x3FF; h = (s >> 16) & 0x1FF; break; }
    case 1: w = h = 1; break;
    case 2: w = h = 8; break;
    default: w = h = 16; break;
    }
    if (w <= 0 || h <= 0) return;
    double dx = 0, dy = 0;
    if (world) {
        const int ix = (int)x, iy = (int)y;
        uint32_t key = sy_hash_step(2166136261u, cmd);
        key = sy_hash_step(key, (uint32_t)(u0 | (v0 << 8)) | ((uint32_t)clut << 16));
        key = sy_hash_step(key, (uint32_t)w | ((uint32_t)h << 16));
        key = sy_hash_step(key, st->texpage);
        sy_world_rec(key, tex, clut, (uint16_t)st->texpage, 1, &ix, &iy, &dx, &dy);
    }
    if (s_collect) return;
    const double x0 = sy_x(v, st, x + dx), y0 = sy_y(v, st, y + dy);
    const double x1 = x0 + w, y1 = y0 + h;
    const uint32_t col = raw ? 0x808080u : (cmd & 0xFFFFFFu);
    PsxPresentationMaterial m;
    sy_base_material(v, st, &m);
    if (semi) m.semi = (int16_t)((st->texpage >> 5) & 3);
    int uu0 = u0, vv0 = v0, uu1, vv1;
    uu1 = (st->texpage & 0x1000u) ? u0 - w : u0 + w;
    vv1 = (st->texpage & 0x2000u) ? v0 - h : v0 + h;
    if (tex) {
        int lim[4];
        psx_uv_rect_limits(uu0, vv0, uu1, vv1, lim);
        psx_uv_rect_mirror_offset(&uu0, &vv0, &uu1, &vv1);
        m.flags |= 1u;
        if (raw) m.flags |= 2u;
        m.texture_version = v->texture;
        m.texpage = (uint16_t)(st->texpage & 0x1FFu);
        m.clut_x = (uint16_t)((clut & 0x3Fu) * 16u);
        m.clut_y = (uint16_t)((clut >> 6) & 0x1FFu);
        m.texture_window = st->twin;
        for (int k = 0; k < 4; ++k) m.uv_limits[k] = (uint16_t)lim[k];
        /* 2D sprites keep exact texels (as the native path), smoothed 2D art xBR. */
        m.filter = (uint8_t)(s_mat_smooth ? 3 : 0);
    }
    const uint32_t cs[3] = { col, col, col };
    const double ax[3] = { x0, x1, x0 }, ay[3] = { y0, y0, y1 };
    const float au[3] = { (float)uu0, (float)uu1, (float)uu0 }, av[3] = { (float)vv0, (float)vv0, (float)vv1 };
    sy_emit(v, &m, ax, ay, au, av, cs);
    const double bx[3] = { x1, x0, x1 }, by[3] = { y0, y1, y1 };
    const float bu[3] = { (float)uu1, (float)uu0, (float)uu1 }, bv[3] = { (float)vv0, (float)vv1, (float)vv1 };
    sy_emit(v, &m, bx, by, bu, bv, cs);
}

static void sy_line(const SyView *v, SyState *st, uint32_t a, uint32_t words, int world) {
    const uint32_t cmd = sy_w(a);
    const uint32_t op = cmd >> 24;
    const int shaded = (op & 0x10) != 0, poly = (op & 8) != 0, semi = (op & 2) != 0;
    double dx = 0, dy = 0;
    if (world) {
        const uint32_t w0 = sy_w(a + 4);
        const uint32_t w1 = sy_w(a + (shaded ? 12 : 8));
        int ix[2] = { ((int32_t)(w0 << 21)) >> 21, ((int32_t)(w1 << 21)) >> 21 };
        int iy[2] = { ((int32_t)((w0 >> 16) << 21)) >> 21, ((int32_t)((w1 >> 16) << 21)) >> 21 };
        sy_world_rec(sy_hash_step(2166136261u, cmd), 0, 0, 0, 2, ix, iy, &dx, &dy);
    }
    if (s_collect) return;
    PsxPresentationMaterial m;
    sy_base_material(v, st, &m);
    if (semi) m.semi = (int16_t)((st->texpage >> 5) & 3);
    uint32_t p = a + 4, end = a + 4 * words;
    uint32_t c0 = cmd & 0xFFFFFFu;
    double x0, y0;
    sy_vertex(p, &x0, &y0); p += 4;
    for (int seg = 0; p < end; ++seg) {
        uint32_t c1 = c0;
        if (shaded) {
            const uint32_t cw = sy_w(p);
            if (poly && (cw & 0xF000F000u) == 0x50005000u) break;
            c1 = cw & 0xFFFFFFu; p += 4;
            if (p >= end) break;
        }
        const uint32_t vw = sy_w(p);
        if (poly && (vw & 0xF000F000u) == 0x50005000u) break;
        double x1, y1;
        sy_vertex(p, &x1, &y1); p += 4;
        const double ax = sy_x(v, st, x0 + dx), ay = sy_y(v, st, y0 + dy);
        const double bx = sy_x(v, st, x1 + dx), by = sy_y(v, st, y1 + dy);
        const int xmajor = fabs(bx - ax) >= fabs(by - ay);
        const double px = xmajor ? 0 : 1, py = xmajor ? 1 : 0;
        const double qx[4] = { ax, bx + (xmajor ? 1 : 0), ax + px, bx + px + (xmajor ? 1 : 0) };
        const double qy[4] = { ay, by + (xmajor ? 0 : 1), ay + py, by + py + (xmajor ? 0 : 1) };
        const float z[3] = { 0, 0, 0 };
        const double t0x[3] = { qx[0], qx[1], qx[2] }, t0y[3] = { qy[0], qy[1], qy[2] };
        const double t1x[3] = { qx[1], qx[2], qx[3] }, t1y[3] = { qy[1], qy[2], qy[3] };
        const uint32_t ca[3] = { c0, c1, c0 }, cb[3] = { c1, c0, c1 };
        sy_emit(v, &m, t0x, t0y, z, z, ca);
        sy_emit(v, &m, t1x, t1y, z, z, cb);
        x0 = x1; y0 = y1; c0 = c1;
        if (!poly) break;
    }
}

static void sy_fill(const SyView *v, uint32_t a) {
    const uint32_t cmd = sy_w(a), xy = sy_w(a + 4), wh = sy_w(a + 8);
    const int x = xy & 0x3F0, y = (xy >> 16) & 0x1FF;
    const int w = ((wh & 0x3FF) + 15) & ~15, h = (wh >> 16) & 0x1FF;
    if (w <= 0 || h <= 0) return;
    double x0 = v->out_x + v->wide_off + (x - v->base_x), x1 = x0 + w;
    const double y0 = v->out_y + (y - v->base_y), y1 = y0 + h;
    if (v->wide_off > 0 && x - v->base_x <= 0 && x - v->base_x + w >= v->native_w) {
        x0 = v->out_x; x1 = v->out_x + v->out_w;
    }
    const uint32_t c = cmd & 0xF8F8F8u;
    PsxPresentationMaterial m;
    memset(&m, 0, sizeof m);
    m.semi = -1;
    m.clip[0] = (int16_t)v->out_x; m.clip[1] = (int16_t)v->out_y;
    m.clip[2] = (int16_t)(v->out_x + v->out_w - 1); m.clip[3] = (int16_t)(v->out_y + v->out_h - 1);
    m.uv_limits[2] = m.uv_limits[3] = 255;
    const float z[3] = { 0, 0, 0 };
    const uint32_t cs[3] = { c, c, c };
    const double ax[3] = { x0, x1, x0 }, ay[3] = { y0, y0, y1 };
    const double bx[3] = { x1, x0, x1 }, by[3] = { y0, y1, y1 };
    sy_emit(v, &m, ax, ay, z, z, cs);
    sy_emit(v, &m, bx, by, z, z, cs);
}

/* One GP0 packet (words after the tag). Returns 0 for an unsupported one. */
/* ---- HUD anchoring --------------------------------------------------------- */
#define SY_HUD_MAX 1024
#define SY_HUD_HASH 2048
typedef struct SyHud { uint32_t p; int16_t x0, y0, x1, y1; int16_t group; int8_t edge; } SyHud;
static SyHud s_hud[SY_HUD_MAX];
static int s_nhud, s_hud_enabled;
static uint32_t s_hud_key[SY_HUD_HASH];   /* command address | 1 per anchored packet */
static int8_t s_hud_val[SY_HUD_HASH];
/* Last classification, for the sy_hud debug command (server thread). */
static char s_hud_report[1024];
static atomic_flag s_hud_report_lock = ATOMIC_FLAG_INIT;

static int sy_hud_edge_of(uint32_t p) {
    uint32_t h = (p >> 2) * 2654435761u >> 21;
    for (int i = 0; i < SY_HUD_HASH; ++i, h = (h + 1) & (SY_HUD_HASH - 1)) {
        if (!s_hud_key[h]) return 0;
        if (s_hud_key[h] == (p | 1u)) return s_hud_val[h];
    }
    return 0;
}

static void sy_hud_put(uint32_t p, int edge) {
    uint32_t h = (p >> 2) * 2654435761u >> 21;
    for (int i = 0; i < SY_HUD_HASH; ++i, h = (h + 1) & (SY_HUD_HASH - 1))
        if (!s_hud_key[h] || s_hud_key[h] == (p | 1u)) { s_hud_key[h] = p | 1u; s_hud_val[h] = (int8_t)edge; return; }
}

/* Screen box of one drawing command (offset applied, origin at the buffer). */
static int sy_hud_box(uint32_t p, uint32_t op, int ox, int oy, int box[4]) {
    int n = 0, xs[4], ys[4];
    if (op >= 0x20 && op < 0x40) {
        const int quad = (op & 8) != 0, tex = (op & 4) != 0, shaded = (op & 0x10) != 0;
        uint32_t q = p + 4;
        for (int i = 0; i < (quad ? 4 : 3); ++i) {
            if (shaded && i) q += 4;
            const uint32_t w = sy_w(q);
            xs[n] = ((int32_t)(w << 21)) >> 21; ys[n] = ((int32_t)((w >> 16) << 21)) >> 21; ++n;
            q += tex ? 8 : 4;
        }
    } else if (op >= 0x60 && op < 0x80) {
        const uint32_t w = sy_w(p + 4);
        const int x = ((int32_t)(w << 21)) >> 21, y = ((int32_t)((w >> 16) << 21)) >> 21;
        const int sz = (op >> 3) & 3;
        int ww = sz == 1 ? 1 : sz == 2 ? 8 : 16, hh = ww;
        if (!sz) { const uint32_t d = sy_w(p + ((op & 4) ? 12 : 8)); ww = d & 0x3FF; hh = (d >> 16) & 0x1FF; }
        xs[0] = x; ys[0] = y; xs[1] = x + ww; ys[1] = y + hh; n = 2;
    } else return 0;
    box[0] = box[2] = xs[0]; box[1] = box[3] = ys[0];
    for (int i = 1; i < n; ++i) {
        if (xs[i] < box[0]) box[0] = xs[i]; if (xs[i] > box[2]) box[2] = xs[i];
        if (ys[i] < box[1]) box[1] = ys[i]; if (ys[i] > box[3]) box[3] = ys[i];
    }
    box[0] += ox; box[2] += ox; box[1] += oy; box[3] += oy;
    return 1;
}

static int sy_hud_root(int i) {
    while (s_hud[i].group != i) i = s_hud[i].group = s_hud[s_hud[i].group].group;
    return i;
}

/* Classifies the screen-space packets of list `ot` and anchors panel groups. */
static void sy_hud_run(uint32_t ot) {
    memset(s_hud_key, 0, sizeof s_hud_key);
    s_nhud = 0;
    const int wide = s_hud_enabled && ws_nw_extra() > 0;
    if ((!wide && !s_hud_smooth && !s_light) || (ot != SY_OT_MAIN && ot != SY_OT_MAIN + 20u)) return;
    GpuDrawingEnvironment env;
    gpu_get_drawing_environment(&env);
    const int base_x = (int)env.area.left, base_y = (int)env.area.top;
    int ox = env.area.offset_x - base_x, oy = env.area.offset_y - base_y;
    const uint32_t wot = SY_OT_WORLD + (ot - SY_OT_MAIN);
    const uint32_t world_lo = sy_w(wot + 4), world_hi = world_lo + (4u << sy_w(wot));
    uint32_t a = sy_w(ot + 16);
    int world = 0;
    for (int n = 0; n < SY_MAX_NODES && s_nhud < SY_HUD_MAX; ++n) {
        a = 0x80000000u | (a & 0xFFFFFFu);
        if ((a & 0x1FFFFFu) > 0x1FFFF0u) break;
        const uint32_t hd = sy_w(a), words = hd >> 24;
        if (!words) world = a >= world_lo && a < world_hi ? 1 :
                            (a >= 0x80133278u && a < 0x801344E8u ? 0 : world);
        else {
            uint32_t p = a + 4;
            const uint32_t end = p + 4 * words;
            while (p < end && s_nhud < SY_HUD_MAX) {
                const uint32_t cmd = sy_w(p), op = cmd >> 24;
                uint32_t len = 1;
                if (op >= 0x20 && op < 0x40) {
                    const int quad = (op & 8) != 0, tex = (op & 4) != 0, shaded = (op & 0x10) != 0;
                    const int k = quad ? 4 : 3;
                    len = 1 + k + (tex ? k : 0) + (shaded ? k - 1 : 0);
                } else if (op >= 0x60 && op < 0x80) {
                    len = 2 + ((op & 4) ? 1 : 0) + (((op >> 3) & 3) == 0 ? 1 : 0);
                } else if (op >= 0x40 && op < 0x60) {
                    len = (op & 8) ? (end - p) / 4 : ((op & 0x10) ? 4 : 3);
                } else if (op == 0x02) len = 3;
                else if (op == 0x80) len = 4;
                else if (op == 0xE5) {
                    ox = (((int32_t)(cmd << 21)) >> 21) - base_x;
                    oy = (((int32_t)((cmd >> 11) << 21)) >> 21) - base_y;
                }
                /* Iluminação: o cenário entra na máscara dos pós-efeitos. */
                if (world && s_light && op >= 0x20 && op < 0x80) { psx_mod_tag_lit_primitive(p - 4u); ++s_light_tagged; }
                int box[4];
                if (!world && p + 4 * len <= end && sy_hud_box(p, op, ox, oy, box)) {
                    SyHud *h = &s_hud[s_nhud];
                    h->p = p; h->x0 = (int16_t)box[0]; h->y0 = (int16_t)box[1];
                    h->x1 = (int16_t)box[2]; h->y1 = (int16_t)box[3];
                    h->group = (int16_t)s_nhud; h->edge = 0;
                    ++s_nhud;
                }
                p += 4 * len;
            }
        }
        if ((hd & 0xFFFFFFu) == 0xFFFFFFu) break;
        a = hd;
    }
    if (s_light_tagged) { psx_mod_counter_add("saiyuki.light.tagged", s_light_tagged); s_light_tagged = 0; }
    if (s_hud_smooth) {
        for (int i = 0; i < s_nhud; ++i) psx_mod_tag_smooth_primitive(s_hud[i].p - 4u);
        if (s_nhud) psx_mod_counter_add("saiyuki.hudsmooth.tagged", 1);
    }
    if (!wide) return;
    /* Pieces that touch belong to one widget. Full-screen pieces (fades,
     * backdrops) join nothing. */
    for (int i = 0; i < s_nhud; ++i) {
        const SyHud *u = &s_hud[i];
        if (u->x1 - u->x0 >= 300) continue;
        for (int j = i + 1; j < s_nhud; ++j) {
            const SyHud *w = &s_hud[j];
            if (w->x1 - w->x0 >= 300) continue;
            if (u->x0 <= w->x1 + 1 && w->x0 <= u->x1 + 1 && u->y0 <= w->y1 + 1 && w->y0 <= u->y1 + 1) {
                const int ri = sy_hud_root(i), rj = sy_hud_root(j);
                if (ri != rj) s_hud[ri > rj ? ri : rj].group = (int16_t)(ri < rj ? ri : rj);
            }
        }
    }
    int gx0[SY_HUD_MAX], gy0[SY_HUD_MAX], gx1[SY_HUD_MAX], gy1[SY_HUD_MAX], gn[SY_HUD_MAX];
    for (int i = 0; i < s_nhud; ++i) gn[i] = 0;
    for (int i = 0; i < s_nhud; ++i) {
        const int r = sy_hud_root(i);
        const SyHud *u = &s_hud[i];
        if (!gn[r]) { gx0[r] = u->x0; gy0[r] = u->y0; gx1[r] = u->x1; gy1[r] = u->y1; }
        else {
            if (u->x0 < gx0[r]) gx0[r] = u->x0; if (u->y0 < gy0[r]) gy0[r] = u->y0;
            if (u->x1 > gx1[r]) gx1[r] = u->x1; if (u->y1 > gy1[r]) gy1[r] = u->y1;
        }
        ++gn[r];
    }
    int len = 0;
    char rep[sizeof s_hud_report];
    rep[0] = 0;
    for (int r = 0; r < s_nhud; ++r) {
        if (!gn[r]) continue;
        const int w = gx1[r] - gx0[r], h = gy1[r] - gy0[r];
        int edge = 0;
        if (w >= 40 && h >= 24 && w < 300) {
            if (gx0[r] >= 128 && gx1[r] >= 240) edge = 1;
            else if (gx1[r] <= 192 && gx0[r] <= 80) edge = -1;
        }
        s_hud[r].edge = (int8_t)edge;
        if (len < (int)sizeof rep - 48)
            len += snprintf(rep + len, sizeof rep - len, "%d,%d,%d,%d:%d:%d ", gx0[r], gy0[r], gx1[r], gy1[r], gn[r], edge);
    }
    int anchored = 0;
    for (int i = 0; i < s_nhud; ++i) {
        const int edge = s_hud[sy_hud_root(i)].edge;
        if (!edge) continue;
        psx_mod_anchor_hud_primitive(s_hud[i].p - 4u, edge);
        sy_hud_put(s_hud[i].p, edge);
        ++anchored;
    }
    if (anchored) psx_mod_counter_add("saiyuki.hud.anchored", 1);
    while (atomic_flag_test_and_set_explicit(&s_hud_report_lock, memory_order_acquire)) {}
    memcpy(s_hud_report, rep, sizeof rep);
    atomic_flag_clear_explicit(&s_hud_report_lock, memory_order_release);
}

static int sy_hud_cmd(const char *args, char *reply, int cap) {
    (void)args;
    while (atomic_flag_test_and_set_explicit(&s_hud_report_lock, memory_order_acquire)) {}
    snprintf(reply, (size_t)cap, "%s", s_hud_report);
    atomic_flag_clear_explicit(&s_hud_report_lock, memory_order_release);
    return 0;
}

static int sy_packet(const SyView *v, SyState *st, uint32_t a, uint32_t words, int world) {
    uint32_t p = a, end = a + 4 * words;
    while (p < end && !s_fail) {
        const uint32_t cmd = sy_w(p), op = cmd >> 24;
        s_emit_mx = s_emit_my = 0;
        s_hud_dx = world ? 0.0 : sy_hud_edge_of(p) * (double)v->wide_off;
        s_mat_smooth = !world && s_hud_smooth;
        uint32_t len;
        if (op == 0x00 || op == 0x01 || (op >= 0x03 && op < 0x20)) { len = 1; }
        else if (op == 0x02) { if (!s_collect) sy_fill(v, p); len = 3; }
        else if (op >= 0x20 && op < 0x40) {
            const int quad = (op & 8) != 0, tex = (op & 4) != 0, shaded = (op & 0x10) != 0;
            const int n = quad ? 4 : 3;
            len = 1 + n + (tex ? n : 0) + (shaded ? n - 1 : 0);
            if (p + 4 * len > end) return 0;
            sy_polygon(v, st, p, world);
        } else if (op >= 0x40 && op < 0x60) {
            sy_line(v, st, p, (end - p) / 4, world);
            if (!(op & 8)) len = (op & 0x10) ? 4 : 3;
            else len = (end - p) / 4;
        } else if (op >= 0x60 && op < 0x80) {
            const int tex = (op & 4) != 0, var = ((op >> 3) & 3) == 0;
            len = 2 + (tex ? 1 : 0) + (var ? 1 : 0);
            if (p + 4 * len > end) return 0;
            sy_rect(v, st, p, world);
        } else if (op == 0x80) {
            /* PsyQ cache-flush idiom: a copy onto itself changes nothing. */
            if (sy_w(p + 4) != sy_w(p + 8)) return 0;
            len = 4;
        } else if (op == 0xE1) { st->texpage = cmd & 0x3FFFu; len = 1; }
        else if (op == 0xE2) { st->twin = cmd & 0xFFFFFu; len = 1; }
        else if (op == 0xE3) { st->area[0] = cmd & 0x3FF; st->area[1] = (cmd >> 10) & 0x1FF; len = 1; }
        else if (op == 0xE4) { st->area[2] = cmd & 0x3FF; st->area[3] = (cmd >> 10) & 0x1FF; len = 1; }
        else if (op == 0xE5) {
            st->ofs_x = ((int32_t)(cmd << 21)) >> 21;
            st->ofs_y = ((int32_t)((cmd >> 11) << 21)) >> 21;
            len = 1;
        } else if (op == 0xE6) { st->mask_set = cmd & 1; st->mask_check = (cmd >> 1) & 1; len = 1; }
        else return 0;
        p += 4 * len;
    }
    return !s_fail;
}

static int sy_build(const SyView *v, SyState *st, uint32_t ot) {
    uint32_t a = sy_w(ot + 16);
    s_ntri = s_nmat = 0;
    s_fail = 0;
    int world = 0;
    for (int n = 0; n < SY_MAX_NODES; ++n) {
        a = 0x80000000u | (a & 0xFFFFFFu);
        if ((a & 0x1FFFFFu) > 0x1FFFF0u) return 0;
        const uint32_t hd = sy_w(a);
        const uint32_t words = hd >> 24;
        if (!words) world = a >= v->world_lo && a < v->world_hi ? 1 :
                            (a >= 0x80133278u && a < 0x801344E8u ? 0 : world);
        else {
            s_tag_addr = a;
            s_tag_bytes = 4u * (words + 1u);
            if (!sy_packet(v, st, a + 4, words, world)) return 0;
        }
        if ((hd & 0xFFFFFFu) == 0xFFFFFFu) return 1;
        a = hd;
    }
    return 0;
}

/* ---- display-rate extras (monitors faster than 60 Hz) ---------------------
 * After the midpoint image (alpha 0.5) the presenter may ask for more images
 * of the same pair up to the next native one (alpha 1). The emulation thread
 * publishes each pair; the GL owner redraws it at alpha. A short spin lock
 * guards the copy (no GL work is done while the emulation thread holds it). */
static PsxPresentationTriangle s_pub_tris[SY_MAX_TRIS], s_alpha_tris[SY_MAX_TRIS];
static PsxPresentationMaterial s_pub_mats[SY_MAX_MATS];
static float s_pub_m[SY_MAX_TRIS][2];
static uint32_t s_pub_ntri, s_pub_nmat;
static uint64_t s_pub_texture;
static uint32_t s_pub_id;          /* pair published last */
static uint32_t s_shown_id;        /* pair whose midpoint was shown (GL owner) */
static atomic_flag s_pub_lock = ATOMIC_FLAG_INIT;

static void sy_lock(void) { while (atomic_flag_test_and_set_explicit(&s_pub_lock, memory_order_acquire)) {} }
static void sy_unlock(void) { atomic_flag_clear_explicit(&s_pub_lock, memory_order_release); }

/* Returns the texture version the previous pair held (to release). */
static uint64_t sy_publish(uint64_t texture) {
    sy_lock();
    const uint64_t old = s_pub_texture;
    memcpy(s_pub_tris, s_tris, s_ntri * sizeof s_tris[0]);
    memcpy(s_pub_mats, s_mats, s_nmat * sizeof s_mats[0]);
    memcpy(s_pub_m, s_tri_m, s_ntri * sizeof s_tri_m[0]);
    s_pub_ntri = s_ntri;
    s_pub_nmat = s_nmat;
    s_pub_texture = texture;
    ++s_pub_id;
    sy_unlock();
    return old;
}

static uint64_t sy_unpublish(void) {
    sy_lock();
    const uint64_t old = s_pub_texture;
    s_pub_texture = 0;
    s_pub_ntri = 0;
    ++s_pub_id;
    sy_unlock();
    return old;
}

static uint64_t sy_prepare(void *user, double alpha) {
    (void)user;
    if (!(alpha > 0.5 && alpha < 1.0)) return 0;
    uint64_t out = 0;
    sy_lock();
    if (s_pub_ntri && s_pub_texture && s_pub_id == s_shown_id) {
        const double k = alpha - 0.5;
        for (uint32_t i = 0; i < s_pub_ntri; ++i) {
            s_alpha_tris[i] = s_pub_tris[i];
            for (int j = 0; j < 3; ++j) {
                s_alpha_tris[i].vertices[j].x += k * s_pub_m[i][0];
                s_alpha_tris[i].vertices[j].y += k * s_pub_m[i][1];
            }
        }
        if (psx_presentation_gpu_render(s_alpha_tris, s_pub_ntri, s_pub_mats, s_pub_nmat))
            out = psx_presentation_gpu_output_version();
    }
    sy_unlock();
    return out;
}

static void sy_drawot_entry(struct CPUState *cpu, uint32_t address) {
    (void)address;
    /* The previous in-between belongs to the repeated present of the image
     * shown before this call. With the render thread that present is replayed
     * later: drain it before withdrawing the in-between. */
    if (atomic_load(&s_ready)) {
        gl_renderer_render_thread_sync("saiyuki_fps60");
        atomic_store(&s_ready, 0);
    }
    if (s_hud_enabled || s_hud_smooth || s_light) sy_hud_run(cpu->gpr[4]);
    if (!s_enabled) return;
    psx_mod_counter_add("saiyuki.fps60.drawot", 1);
    const uint32_t ot = cpu->gpr[4];
    if (ot != SY_OT_MAIN && ot != SY_OT_MAIN + 20u) {
        psx_mod_counter_add("saiyuki.fps60.other_ot", 1);
        s_prev_cam.valid = 0;
        s_prev_ok = 0;
        return;
    }

    int16_t m[9];
    int32_t t[3];
    memcpy(m, g_psx_ram + (SY_CAMERA & 0x1FFFFFu), sizeof m);
    memcpy(t, g_psx_ram + ((SY_CAMERA + 20u) & 0x1FFFFFu), sizeof t);
    /* Orthographic view only (row 3 zero): there a pan is an exact 2D shift. */
    const int same_view = s_prev_cam.valid && !memcmp(m, s_prev_cam.m, sizeof m) &&
                          t[2] == s_prev_cam.t[2] && !m[6] && !m[7] && !m[8];
    const int32_t ddx = s_prev_cam.t[0] - t[0], ddy = s_prev_cam.t[1] - t[1];
    memcpy(s_prev_cam.m, m, sizeof m);
    memcpy(s_prev_cam.t, t, sizeof t);
    s_prev_cam.valid = 1;

    GpuDisplayInfo di;
    GpuDrawingEnvironment env;
    gpu_get_display_info(&di);
    gpu_get_drawing_environment(&env);
    if (di.depth24 || di.disabled || di.width != 320u || di.height == 0) {
        psx_mod_counter_add("saiyuki.fps60.display", 1);
        s_prev_ok = 0;
        return;
    }
    /* GsSwapDispBuff already ran: image N is displayed, N+1 is drawn elsewhere. */
    if (di.display_x == env.area.left && di.display_y == env.area.top) {
        psx_mod_counter_add("saiyuki.fps60.same_buffer", 1);
        s_prev_ok = 0;
        return;
    }

    SyView v;
    memset(&v, 0, sizeof v);
    v.native_w = 320;
    v.wide_off = ws_nw_extra() > 0 ? ws_nw_extra() / 2 : 0;
    v.base_x = (int)env.area.left;
    v.base_y = (int)env.area.top;
    v.out_x = v.wide_off > 0 ? 0 : (int)di.display_x;
    v.out_y = (int)di.display_y;
    v.out_w = v.native_w + 2 * v.wide_off;
    v.out_h = (int)di.height;
    const uint32_t wot = SY_OT_WORLD + (ot - SY_OT_MAIN);
    v.world_lo = sy_w(wot + 4);
    v.world_hi = v.world_lo + (4u << sy_w(wot));
    v.filter = gr_texture_filter();
    if (v.filter < 0 || v.filter > 3) v.filter = 0;

    SyState st0;
    memset(&st0, 0, sizeof st0);
    st0.texpage = env.mode & 0x3FFFu;
    st0.twin = env.texture_window & 0xFFFFFu;
    st0.area[0] = (int)env.area.left; st0.area[1] = (int)env.area.top;
    st0.area[2] = (int)env.area.right; st0.area[3] = (int)env.area.bottom;
    st0.ofs_x = env.area.offset_x; st0.ofs_y = env.area.offset_y;

    /* First walk: the world primitives of N+1, kept as next frame's N. */
    SyState st = st0;
    s_cur ^= 1;
    s_nrec[s_cur] = 0;
    s_rec_over = 0;
    s_collect = 1;
    const int listed = sy_build(&v, &st, ot) && !s_rec_over;
    s_collect = 0;
    if (!listed) {
        psx_mod_counter_add("saiyuki.fps60.refused", 1);
        s_prev_ok = 0;
        return;
    }
    if (!same_view || ddx > SY_MAX_CUT || ddx < -SY_MAX_CUT ||
        ddy > SY_MAX_CUT || ddy < -SY_MAX_CUT) {
        psx_mod_counter_add(same_view ? "saiyuki.fps60.cut" : "saiyuki.fps60.view_changed", 1);
        s_prev_ok = 1;
        return;
    }
    /* World points move by -(change of TR) between N and N+1. */
    const int moved = s_prev_ok ? sy_match(-ddx, -ddy) : 0;
    const int had_prev = s_prev_ok;
    s_prev_ok = 1;
    if (!had_prev || (!moved && !ddx && !ddy)) return;
    if (moved) psx_mod_counter_add("saiyuki.fps60.units_moved", 1);

    v.texture = psx_presentation_gpu_snapshot();
    if (!v.texture) {
        psx_mod_counter_add("saiyuki.fps60.no_snapshot", 1);
        return;
    }
    st = st0;
    s_apply_i = 0;
    const int built = sy_build(&v, &st, ot) && s_apply_i == s_nrec[s_cur];
    int ok = 0;
    if (built && s_ntri)
        ok = psx_presentation_gpu_render(s_tris, s_ntri, s_mats, s_nmat);
    psx_mod_counter_add(ok ? "saiyuki.fps60.built" : "saiyuki.fps60.refused", 1);
    if (!ok) {
        psx_presentation_gpu_release(v.texture);
        return;
    }
    s_ready_x = v.out_x; s_ready_y = v.out_y; s_ready_w = v.out_w; s_ready_h = v.out_h;
    /* The pair stays available to display-rate extras until the next one. */
    const uint64_t old_texture = sy_publish(v.texture);
    if (old_texture) psx_presentation_gpu_release(old_texture);
    atomic_store(&s_ready, 1);
}

/* GL owner, at every native present. Only the repeated present of the image
 * the pair started from shows the in-between. */
static int sy_provider(void *user, int x, int y, int w, int h, int repeated, int crop[4]) {
    (void)user;
    if (!repeated || !atomic_load(&s_ready)) return 0;
    if (y != s_ready_y || w != s_ready_w || h != s_ready_h) return 0;
    if (s_ready_w == 320 && x != s_ready_x) return 0;
    crop[0] = s_ready_x; crop[1] = s_ready_y; crop[2] = s_ready_w; crop[3] = s_ready_h;
    sy_lock();
    s_shown_id = s_pub_id;
    sy_unlock();
    return 1;
}

/* Alone (60 FPS off): the HUD hook classifies; with it, sy_drawot_entry does. */
static void sy_hud_entry(struct CPUState *cpu, uint32_t address) {
    (void)address;
    if (s_hud_enabled && !s_enabled) sy_hud_run(cpu->gpr[4]);
}

/* HUD smoothing without the HUD placement: classify here unless another
 * GsDrawOt hook already does. */
static void sy_hudsmooth_entry(struct CPUState *cpu, uint32_t address) {
    (void)address;
    if (s_hud_smooth && !s_hud_enabled && !s_enabled) sy_hud_run(cpu->gpr[4]);
}
static void saiyuki_hudsmooth_activate(void) { s_hud_smooth = 1; }
static void saiyuki_hudsmooth_reset(void) { s_hud_smooth = 0; }

/* ---- Texto em HD ---------------------------------------------------------
 * 0x80014D68(window, index) writes one 8x12 glyph of the dialogue/menu font
 * (FONT.GRP in RAM, glyph(index) = 0x80117E28 + index*48, index = char-0x20)
 * into the window's 4bpp VRAM area: texel x = word_x*4 + margin + cursor,
 * ink = colour+8, shadow = colour+3 for colours 5..7 and 11 otherwise
 * (0x80014B54). Each glyph is reported to the runtime, which draws the
 * vector-font shape from saiyuki_hdfont.h while VRAM still holds it. */
#include "saiyuki_hdfont.h"
#define SY_PUTGLYPH12 0x80014D68u
#define SY_FONT12 0x80117E28u
/* 0x80014CBC(window, index) writes one 8x8 glyph of the HUD digit/caps font
 * (glyph(index) = 0x80117218 + index*32, index < 58) as a word-aligned 2x8
 * LoadImage at y + 4. Nibbles 0/1 stay, 2/3 become n + 2k with k = 1 for
 * colour 5, 2 for colour 2, else 0 (0x80014A90). */
#define SY_PUTGLYPH8 0x80014CBCu
#define SY_FONT8 0x80117218u
#define SY_GLYPH8_ID 128u
static int s_text_hd;
static uint8_t s_glyph_defined[SY_HDFONT_COUNT];
static uint8_t s_glyph8_defined[SY_HDFONT8_COUNT];

static int sy_glyph_define(unsigned idx) {
    if (s_glyph_defined[idx]) return 1;
    uint8_t native[8 * 12], hd[SY_HDFONT_W * SY_HDFONT_H];
    for (unsigned i = 0; i < 48; ++i) {
        const uint8_t b = psx_mod_read_byte(SY_FONT12 + idx * 48u + i);
        for (unsigned k = 0; k < 2; ++k) {
            const unsigned n = (b >> (4 * k)) & 15u;
            native[i * 2 + k] = n == 15 ? 1 : n == 10 ? 2 : 0;
        }
    }
    for (unsigned i = 0; i < sizeof hd; ++i)
        hd[i] = (sy_hdfont[idx][i >> 2] >> ((i & 3) * 2)) & 3u;
    if (!psx_mod_hd_glyph_define((uint16_t)idx, 8, 12, SY_HDFONT_H / SY_HDFONT_SCALE,
                                 SY_HDFONT_SCALE, native, hd)) return 0;
    s_glyph_defined[idx] = 1;
    return 1;
}

static void sy_glyph12_entry(struct CPUState *cpu, uint32_t address) {
    (void)address;
    if (!s_text_hd) return;
    const uint32_t w = cpu->gpr[4];
    const unsigned idx = cpu->gpr[5] & 0xFFu;
    if (idx >= SY_HDFONT_COUNT || !sy_glyph_define(idx)) return;
    const int x = psx_mod_read_half(w + 76u) * 4 + psx_mod_read_byte(w + 88u) +
                  (int16_t)psx_mod_read_half(w + 84u);
    const int y = psx_mod_read_half(w + 78u) + psx_mod_read_byte(w + 89u) +
                  (int16_t)psx_mod_read_half(w + 86u);
    if (x < 0 || y < 0) return;
    const unsigned col = psx_mod_read_byte(w + 96u);
    const unsigned ink = (col + 8u) & 15u;
    const unsigned shadow = (col - 5u < 3u) ? col + 3u : 11u;
    psx_mod_hd_glyph_place((uint16_t)idx, (uint16_t)x, (uint16_t)y, (uint8_t)ink, (uint8_t)shadow, 0);
    psx_mod_counter_add("saiyuki.texthd.glyphs", 1);
}

static int sy_glyph8_define(unsigned idx) {
    if (s_glyph8_defined[idx]) return 1;
    uint8_t native[8 * 8], hd[32 * 32];
    for (unsigned i = 0; i < 32; ++i) {
        const uint8_t b = psx_mod_read_byte(SY_FONT8 + idx * 32u + i);
        for (unsigned k = 0; k < 2; ++k) {
            const unsigned n = (b >> (4 * k)) & 15u;
            native[i * 2 + k] = n == 2 ? 1 : n == 3 ? 2 : n == 1 ? 3 : 0;
        }
    }
    for (unsigned i = 0; i < sizeof hd; ++i)
        hd[i] = (sy_hdfont8[idx][i >> 2] >> ((i & 3) * 2)) & 3u;
    if (!psx_mod_hd_glyph_define((uint16_t)(SY_GLYPH8_ID + idx), 8, 8, 8, 4, native, hd)) return 0;
    s_glyph8_defined[idx] = 1;
    return 1;
}

static void sy_glyph8_entry(struct CPUState *cpu, uint32_t address) {
    (void)address;
    if (!s_text_hd) return;
    const uint32_t w = cpu->gpr[4];
    const unsigned idx = cpu->gpr[5] & 0xFFu;
    if (idx >= SY_HDFONT8_COUNT || !sy_hdfont8_ok[idx] || !sy_glyph8_define(idx)) return;
    int off = psx_mod_read_byte(w + 88u) + (int16_t)psx_mod_read_half(w + 84u);
    off = off < 0 ? (off + 3) >> 2 : off >> 2;              /* MIPS: sra after +3 bias */
    const int word_x = psx_mod_read_half(w + 76u) + off;
    const int y = psx_mod_read_half(w + 78u) + psx_mod_read_byte(w + 89u) +
                  (int16_t)psx_mod_read_half(w + 86u) + 4;
    if (word_x < 0 || y < 0) return;
    const unsigned col = psx_mod_read_byte(w + 96u);
    const unsigned k = col == 5 ? 1u : col == 2 ? 2u : 0u;
    psx_mod_hd_glyph_place((uint16_t)(SY_GLYPH8_ID + idx), (uint16_t)(word_x * 4), (uint16_t)y,
                           (uint8_t)(2 + 2 * k), (uint8_t)(3 + 2 * k), 1);
    psx_mod_counter_add("saiyuki.texthd.glyphs8", 1);
}
static void saiyuki_texthd_activate(void) { s_text_hd = 1; psx_mod_counter_add("saiyuki.texthd.activated", 1); }
static void saiyuki_texthd_reset(void) {
    s_text_hd = 0;
    psx_mod_hd_glyph_clear();
}

/* ---- Iluminação ------------------------------------------------------------
 * A câmera ortográfica não dá profundidade ao renderizador, então o plugin
 * marca os pacotes do mundo (sy_hud_run) e liga a cadeia de pós-efeitos
 * lighting/lighting.pfx do pacote, que só mexe nos pixels marcados. */
static int s_light_set_shader;
static char s_light_path[1024];
static unsigned s_light_check, s_light_tries;
/* As configurações de vídeo ([video] post_shader) são aplicadas depois da
 * ativação: o shader entra no primeiro quadro e volta se for removido. */
static void sy_light_frame(void) {
    if (!s_light || !s_light_path[0] || gr_backend() != GR_BACKEND_OPENGL) return;
    if ((s_light_check++ % 120u) != 0 && s_light_set_shader) return;
    if (!s_light_set_shader || (s_light_tries < 8 && !gl_renderer_post_shader_loaded())) {
        ++s_light_tries;            /* um shader que não compila não fica recarregando */
        gl_renderer_set_post_shader(s_light_path);
        s_light_set_shader = 1;
        psx_mod_counter_add("saiyuki.light.shader_set", 1);
    }
}
static void sy_light_entry(struct CPUState *cpu, uint32_t address) {
    (void)address;
    sy_light_frame();
    if (s_light && !s_hud_enabled && !s_hud_smooth && !s_enabled) sy_hud_run(cpu->gpr[4]);
}
static void sy_light_amount(const char *value) {
    const float amount = value && *value ? (float)atoi(value) / 100.0f : 1.0f;
    psx_host_set_post_uniform("u_amount", amount, 0.0f, 0.0f, 0.0f);
}
static int sy_light_option(const char *option_id, const char *value) {
    if (!option_id || strcmp(option_id, "intensity")) return 0;
    sy_light_amount(value);
    return 1;
}
static void saiyuki_light_activate(void) {
    char path[1024], value[32];
    s_light = 1;
    s_light_path[0] = 0;
    s_light_check = s_light_tries = 0;
    if (psx_mod_current_resource_path("shaders", path, sizeof path))
        snprintf(s_light_path, sizeof s_light_path, "%s/lighting.pfx", path);
    sy_light_amount(psx_mod_current_option_value("intensity", value, sizeof value) ? value : NULL);
    psx_mod_counter_add("saiyuki.light.activated", 1);
}
static void saiyuki_light_reset(void) {
    s_light = 0;
    if (s_light_set_shader) gl_renderer_set_post_shader("");
    s_light_set_shader = 0;
}

static void saiyuki_hud_activate(void) { s_hud_enabled = 1; }

static void saiyuki_hud_reset(void) {
    s_hud_enabled = 0;
    s_nhud = 0;
    memset(s_hud_key, 0, sizeof s_hud_key);
}

static void saiyuki_fps60_activate(void) {
    psx_mod_counter_add("saiyuki.fps60.activated", 1);
    s_enabled = 1;
    s_prev_cam.valid = 0;
    s_prev_ok = 0;
    atomic_store(&s_ready, 0);
    psx_presentation_gpu_set_provider(sy_provider, NULL);
    /* Faster monitors: extra images between the midpoint and the next native
     * one. The in-between redraws the whole native-wide view when wide. */
    psx_presentation_gpu_set_display_rate(sy_prepare);
    psx_presentation_gpu_set_wide_display_rate(1);
    /* Rate follows the monitor; PSX_SAIYUKI_DISPLAY_FPS forces one (tests). */
    const char *fps = getenv("PSX_SAIYUKI_DISPLAY_FPS");
    if (fps && *fps) (void)psx_presentation_gpu_set_target_fps(atoi(fps));
}

static void saiyuki_reset(void) {
    if (s_enabled) {
        psx_presentation_gpu_set_display_rate(NULL);
        psx_presentation_gpu_set_provider(NULL, NULL);
        const uint64_t old = sy_unpublish();
        if (old) psx_presentation_gpu_release(old);
    }
    s_enabled = 0;
    s_prev_cam.valid = 0;
    s_prev_ok = 0;
    atomic_store(&s_ready, 0);
}

static void saiyuki_state_loaded(void) {
    s_prev_cam.valid = 0;
    s_prev_ok = 0;
    atomic_store(&s_ready, 0);
}

PSX_MOD_CONSTRUCTOR(register_saiyuki_remaster) {
    /* The in-game menu (F10, Ctrl+L or Select+L3) with its Mods section:
     * recomp-ui offers it on its own only to multi-disc titles. */
#if defined(SY_HAVE_MENU)
    (void)psx_menu_set_provider(recomp_ui_psx_menu_provider());
#endif
    (void)psx_mod_register_activation_plugin("saiyuki.widescreen",
                                             saiyuki_widescreen_activate);
    (void)psx_mod_register_activation_plugin("saiyuki.fps60", saiyuki_fps60_activate);
    (void)psx_mod_register_function_entry_plugin("saiyuki.fps60", SY_GSDRAWOT,
                                                 sy_drawot_entry);
    (void)psx_mod_register_savestate_plugin("saiyuki.fps60", saiyuki_state_loaded);
    (void)psx_mod_register_session_reset_plugin("saiyuki.fps60", saiyuki_reset);
    (void)psx_mod_register_activation_plugin("saiyuki.hud", saiyuki_hud_activate);
    (void)psx_mod_register_function_entry_plugin("saiyuki.hud", SY_GSDRAWOT, sy_hud_entry);
    (void)psx_mod_register_session_reset_plugin("saiyuki.hud", saiyuki_hud_reset);
    (void)psx_mod_register_command("sy_hud", sy_hud_cmd);
    (void)psx_mod_register_activation_plugin("saiyuki.hudsmooth", saiyuki_hudsmooth_activate);
    (void)psx_mod_register_function_entry_plugin("saiyuki.hudsmooth", SY_GSDRAWOT, sy_hudsmooth_entry);
    (void)psx_mod_register_session_reset_plugin("saiyuki.hudsmooth", saiyuki_hudsmooth_reset);
    (void)psx_mod_register_activation_plugin("saiyuki.light", saiyuki_light_activate);
    (void)psx_mod_register_function_entry_plugin("saiyuki.light", SY_GSDRAWOT, sy_light_entry);
    (void)psx_mod_register_session_reset_plugin("saiyuki.light", saiyuki_light_reset);
    (void)psx_mod_register_option_changed_plugin("saiyuki.light", sy_light_option);
    (void)psx_mod_register_activation_plugin("saiyuki.texthd", saiyuki_texthd_activate);
    (void)psx_mod_register_function_entry_plugin("saiyuki.texthd", SY_PUTGLYPH12, sy_glyph12_entry);
    (void)psx_mod_register_function_entry_plugin("saiyuki.texthd", SY_PUTGLYPH8, sy_glyph8_entry);
    (void)psx_mod_register_session_reset_plugin("saiyuki.texthd", saiyuki_texthd_reset);
}
