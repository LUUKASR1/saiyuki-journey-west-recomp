"""Traduz os textos em imagem dos GRP (faixa de batalha, nomes de lugar...).

Uso:
  python -I tools/saiyuki_grp.py build [--preview <pasta>]
Lê extracted/GRP/*.GRP (originais) e script_ptbr/GRP.tsv; grava build_ptbr/files/GRP/.
Os glifos vêm das próprias imagens do jogo (tools/saiyuki_glyphs.py); acentos são desenhados.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from saiyuki_glyphs import segment, Atlas  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "extracted", "GRP")
OUT = os.path.join(ROOT, "build_ptbr", "files", "GRP")
SPEC = os.path.join(ROOT, "script_ptbr", "GRP.tsv")

# ---- formatos ----
WP_ENTRY, WP_IMG = 0x80E0, 0x20          # WPNAME: [0x20 cab][256x256 4bpp][6 CLUTs] x 134
ST_HDR, ST_ENTRY = 0xA0, 0x8000          # STNAME: [0xA0 zeros][256x256 4bpp] x 62

# linhas únicas de objetivo, na ordem em que aparecem nas entradas 0..132
WP_EN = ["Remove charm from rock", "Defeat all enemies", "Defeat the Dragon", "Help Gojo Escape",
         "Defeat Old Man Nyoi", "Defeat Rhinon", "Defeat Madame P. Ivy", "Defeat Mahoraga",
         "Remove all pools of blood", "Defeat Yaksa", "Defeat King Kobi", "Defeat Master Tigra",
         "Defeat Vala and Apsara", "Defeat Prince Reikan", "Defeat Lady Tessen", "Defeat Kinkaku",
         "Defeat Ginkaku", "Defeat Windy", "Defeat Chin Genshi", "Defeat Master Ko", "Defeat Nagini",
         "Defeat Master Baa", "Defeat Kid Pyric", "Defeat Mad Turtle", "Defeat Scorpia",
         "Defeat Lord Taurus", "Defeat Deva", "Defeat Vala", "Defeat Apsara", "Defeat Garda",
         "Defeat Asura", "Defeat the bandits", "Defeat Madame Bones"]
WP_BIG = (2, 52)       # faixa "Battle!"
WP_HEAD = (64, 102)    # faixa "Objective"
WP_LINE = (126, 152)   # faixa do objetivo
ST_MAIN = (24, 66)
ST_SUB = (68, 96)
MAXW = 252


def load4(buf, base, w=256, h=256):
    pitch = w // 2
    return [[(buf[base + y * pitch + x // 2] >> (4 * (x & 1))) & 15 for x in range(w)] for y in range(h)]


def store4(buf, base, img):
    w = len(img[0])
    for y, row in enumerate(img):
        o = base + y * (w // 2)
        for x in range(0, w, 2):
            buf[o + x // 2] = (row[x] & 15) | ((row[x + 1] & 15) << 4)


def clear(img, y0, y1):
    for y in range(y0, y1):
        img[y] = [0] * len(img[y])


def nchars(t):
    return len(t.replace(" ", ""))


def ink_center(img, y0, y1):
    xs = [x for y in range(y0, y1) for x, v in enumerate(img[y]) if v]
    return (min(xs) + max(xs) + 1) / 2 if xs else len(img[0]) / 2


def baseline_of(atlas, img, y0, y1, text):
    segs = segment(img, 0, y0, 256, y1, nchars(text))
    chars = [c for c in text if c != " "]
    bl = [s["y1"] for c, s in zip(chars, segs) if c in "acemnorsuvwxz"]
    if not bl:
        bl = [s["y1"] for c, s in zip(chars, segs) if c.isupper()]
    bl.sort()
    return bl[len(bl) // 2]


def read_spec():
    spec = {}
    for line in open(SPEC, encoding="utf8"):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        k, en, pt = line.split("\t")
        spec[k] = (en, [a.strip() for a in pt.split("|")])
    return spec


def pick(atlas, alts, key, warn, maxw=MAXW, fallbacks=()):
    """Primeira alternativa que cabe; se nenhuma, aperta o espaçamento (até -2 px por letra)."""
    ok = []
    for a in alts:
        miss = atlas.ensure(a, fallbacks)
        if miss:
            warn.append(f"{key}: sem glifo {''.join(sorted(set(miss)))} em '{a}'")
            continue
        ok.append(a)
        if atlas.width(a) <= maxw:
            return a, {}
    for track in (-1, -2):
        for a in ok:
            kw = {"track": track, "space": max(4, round(atlas.space * (0.85 if track == -1 else 0.7)))}
            if atlas.width(a, **kw) <= maxw:
                warn.append(f"{key}: '{a}' com espaçamento {track}")
                return a, kw
    if ok:
        kw = {"track": -2, "space": max(4, round(atlas.space * 0.7))}
        warn.append(f"{key}: '{ok[-1]}' tem {atlas.width(ok[-1], **kw)} px (máx {maxw})")
        return ok[-1], kw
    return None, {}


# ---------- WPNAME ----------
def build_wpname(spec, warn, previews):
    src = open(os.path.join(SRC, "WPNAME.GRP"), "rb").read()
    buf = bytearray(src)
    imgs = [load4(src, WP_IMG + k * WP_ENTRY) for k in range(133)]
    # agrupa por linha de objetivo
    key_of, first = [], {}
    for k, im in enumerate(imgs):
        b = bytes(v for y in range(*WP_LINE) for v in im[y])
        if b not in first:
            first[b] = len(first)
        key_of.append(first[b])
    reps = {}
    for k, n in enumerate(key_of):
        reps.setdefault(n, k)
    obj = Atlas("obj")
    for n, k in reps.items():
        if not obj.add_line(WP_EN[n], segment(imgs[k], 0, WP_LINE[0], 256, WP_LINE[1], nchars(WP_EN[n]))):
            warn.append(f"WP: segmentação falhou em '{WP_EN[n]}'")
    obj.finish()
    head = Atlas("head")
    head.add_line("Objective", segment(imgs[0], 0, WP_HEAD[0], 256, WP_HEAD[1], 9))
    head.finish()
    # "Battle!" tem degradê por coluna: normaliza para intensidade cheia antes de recortar
    norm = [row[:] for row in imgs[0]]
    G = big_gradient(imgs[0])
    for x in range(256):
        for y in range(*WP_BIG):
            if norm[y][x]:
                norm[y][x] = min(15, max(1, round(norm[y][x] * 15 / G[x])))
    big = Atlas("big")
    big.add_line("Battle!", segment(norm, 0, WP_BIG[0], 256, WP_BIG[1], 7))
    big.finish()
    return buf, imgs, key_of, obj, head, big


def finish_wpname(spec, warn, previews, state, name_atlas):
    buf, imgs, key_of, obj, head, big = state
    bl_line = baseline_of(obj, imgs[reps0(key_of)], *WP_LINE, WP_EN[0])
    bl_head = baseline_of(head, imgs[0], *WP_HEAD, "Objective")
    # "Battle!": tira o degradê horizontal (vira alfa) e reaplica no texto novo
    big_txt, big_kw = pick(big, spec["WP.big"][1], "WP.big", warn,
                           fallbacks=[(name_atlas, big.xheight / name_atlas.xheight)])
    head_txt, head_kw = pick(head, spec["WP.head"][1], "WP.head", warn,
                             fallbacks=[(name_atlas, head.xheight / name_atlas.xheight)])
    lines = {}
    for n, en in enumerate(WP_EN):
        k = f"WP.{n}"
        lines[n] = pick(obj, spec[k][1], k, warn)
    bl_big = baseline_of(big, imgs[0], *WP_BIG, "Battle!")
    for k, im in enumerate(imgs):
        out = [row[:] for row in im]
        # degradê da palavra grande desta entrada (varia entre entradas)
        y0, y1 = WP_BIG
        G = big_gradient(im)
        xs = [x for x in range(256) if any(im[y][x] for y in range(y0, y1))]
        gx0, gx1 = xs[0], xs[-1]
        clear(out, *WP_BIG)
        clear(out, *WP_HEAD)
        clear(out, *WP_LINE)
        if big_txt:
            w = big.width(big_txt, **big_kw)
            cx = (gx0 + gx1 + 1) / 2
            nx0 = cx - w / 2

            def grad(x, y, v, nx0=nx0, w=w, G=G, gx0=gx0, gx1=gx1):
                t = (x - nx0) / max(1, w)
                ox = min(max(int(round(gx0 + t * (gx1 - gx0))), 0), 255)
                return max(1, round(v * G[ox] / 15))
            big.draw(out, big_txt, cx, bl_big, intensity=grad, **big_kw)
        if head_txt:
            head.draw(out, head_txt, ink_center(im, *WP_HEAD), bl_head, **head_kw)
        t, kw = lines[key_of[k]]
        if t:
            obj.draw(out, t, ink_center(im, *WP_LINE), bl_line, **kw)
        store4(buf, WP_IMG + k * WP_ENTRY, out)
        if k in (0,) or k == reps0(key_of, key_of[k]):
            previews.setdefault("wpname", []).append(out)
    return buf


RES_OFF = 133 * WP_ENTRY      # entrada sem cabeçalho: imagem 256x256 direto
RES_BUTTONS = ["Exp", "Turns", "Bonus", "Total", "WereExp", "WereLevel", "Results", "GroupSize", "Retired", "Booty"]


def draw_mask(out, m, x, y, val):
    for r, row in enumerate(m):
        for q, v in enumerate(row):
            if v and 0 <= y + r < len(out) and 0 <= x + q < len(out[0]):
                out[y + r][x + q] = val(q, r) if callable(val) else val


def build_results(buf, spec, warn, previews, name_atlas):
    from saiyuki_glyphs import components
    import saiyuki_ttf as T
    im = load4(buf, RES_OFF)
    out = [row[:] for row in im]
    # "Victory" (fonte desenhada grande)
    vic = Atlas("victory")
    vic.add_line("Victory", segment(im, 0, 0, 256, 50, 7))
    vic.finish()
    bl = baseline_of(vic, im, 0, 50, "Victory")
    t, kw = pick(vic, spec["RES.big"][1], "RES.big", warn,
                 fallbacks=[(name_atlas, vic.xheight / name_atlas.xheight)])
    cx = ink_center(im, 0, 50)
    # apaga a palavra (o 'y' desce até ~linha 53; os brilhos começam em 58)
    xs = [x for y in range(0, 50) for x in range(256) if im[y][x]]
    for y in range(0, 56):
        for x in range(min(xs) - 2, min(256, max(xs) + 3)):
            out[y][x] = 0
    if t:
        vic.draw(out, t, cx, bl, **kw)
    # botões: componentes grandes com ~19 px de altura, em ordem (y, x)
    btn = []
    for c in components(im, 0, 50, 256, 256):
        xs, ys = [p[0] for p in c], [p[1] for p in c]
        if len(c) > 900 and 17 <= max(ys) - min(ys) <= 20:
            btn.append((min(ys), min(xs), max(xs), max(ys)))
    btn.sort()
    if len(btn) != len(RES_BUTTONS):
        warn.append(f"RES: achei {len(btn)} botões")
    # molde limpo: pontas e coluna do corpo do botão "Exp" (texto longe das pontas)
    ty0, tx0, tx1, ty1 = btn[0]
    CAP = 10
    lcap = [im[y][tx0:tx0 + CAP] for y in range(ty0, ty1 + 1)]
    rcap = [im[y][tx1 - CAP + 1:tx1 + 1] for y in range(ty0, ty1 + 1)]
    body = [im[y][tx0 + CAP] for y in range(ty0, ty1 + 1)]
    for (y0, x0, x1, y1), key in zip(btn, RES_BUTTONS):
        for r in range(y1 - y0 + 1):
            row = out[y0 + r]
            row[x0:x0 + CAP] = lcap[r]
            row[x1 - CAP + 1:x1 + 1] = rcap[r]
            for x in range(x0 + CAP, x1 - CAP + 1):
                row[x] = body[r]
        room = (x1 - CAP) - (x0 + CAP) + 1
        for txt in spec[f"RES.{key}"][1]:
            for fnt in ("tahoma.ttf", "arial.ttf"):
                m, top, capt = T.mask(txt, fnt, 11, cap=9)
                if len(m[0]) + 2 <= room:
                    break
            if len(m[0]) + 2 <= room:
                break
        w = len(m[0])
        if w + 2 > room:
            warn.append(f"RES.{key}: '{txt}' tem {w} px (botão {room})")
        ol = T.outline(m)
        tx = round((x0 + x1 + 1) / 2 - w / 2)
        ty = y0 + 14 - top            # última linha da maiúscula em y0+13, como o original
        draw_mask(out, ol, tx - 1, ty - 1, 2)
        draw_mask(out, m, tx, ty, 13)
    # "Level Up!": degradê vertical 13..4 sem contorno, traço de 3 px
    txt = spec["RES.LevelUp"][1][0]
    m, top, capt = T.mask(txt, "verdanab.ttf", 12, cap=10, bolden=1)
    for y in range(144, 159):
        for x in range(0, 72):
            out[y][x] = 0
    w = len(m[0])
    if w > 70:
        warn.append(f"RES.LevelUp: '{txt}' tem {w} px (máx 70)")
    ty = 155 - top
    draw_mask(out, m, max(0, round(36 - w / 2)), ty, lambda q, r: max(1, min(13, 13 - (ty + r - 145))))
    store4(buf, RES_OFF, out)
    previews["results"] = [out]


# ---------- PACK.GRP ----------
PACK_TAB = 0xAE4A8     # tabela de offsets no SLUS (37 imagens + fim)
PACK_DIM = 0xAE540     # (w, h) u16 de cada imagem
TITLE_CELLS = [(0, 0, "NewGame"), (96, 0, "NewGame"), (0, 16, "Continue"), (96, 16, "Continue"),
               (0, 32, "Options"), (96, 32, "Options"), (0, 48, "Diary"), (96, 48, "Diary"),
               (0, 64, "NewGame"), (96, 64, "Bonus"), (96, 80, "NewGame")]   # células 96x16; o 2º "New Game" da direita começa em x=104
TITLE_GRAD = [4, 3, 3, 3, 2, 1, 1, 1, 2, 4, 4, 4, 4]   # índice do preenchimento por linha (a partir do topo da maiúscula)
PRESS_OUT, PRESS_FILL = (99, 110), (116, 124)          # camadas de "PRESS START BUTTON"
PRESS_GRAD = [5, 3, 1, 1, 1, 2, 4, 6]
PRESS_K = [(-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (2, 1), (1, 2), (2, 2)]


def pack_table():
    import struct
    slus = open(os.path.join(ROOT, "extracted", "SLUS_013.81"), "rb").read()
    offs = [struct.unpack_from("<I", slus, PACK_TAB + 4 * i)[0] for i in range(38)]
    dims = [struct.unpack_from("<HH", slus, PACK_DIM + 4 * i) for i in range(37)]
    return offs, dims


def build_title(buf, off, spec, warn, previews):
    """Entrada 2: rótulos do menu do título (200x152, 4bpp) e 'PRESS START BUTTON'."""
    import saiyuki_ttf as T
    W, H = 200, 152
    im = [[(buf[off + y * 100 + x // 2] >> (4 * (x & 1))) & 15 for x in range(W)] for y in range(H)]
    out = [row[:] for row in im]
    for cx0, cy0, key in TITLE_CELLS:
        txt = spec[f"TITLE.{key}"][1][0]
        m, top, capt = T.mask(txt, "arialbd.ttf", 13, cap=10)
        desc = len(m) - top                  # linhas abaixo da linha de base
        w = len(m[0])
        if w + 2 > 96:
            warn.append(f"TITLE.{key}: '{txt}' tem {w} px (máx 94)")
        for y in range(cy0, cy0 + 16):
            for x in range(cx0, min(W, cx0 + 96)):
                out[y][x] = 0
        captop = cy0 + 3 - (1 if desc > 0 else 0)
        ty = captop + capt - top
        tx = cx0 + 50 - w // 2

        def fill(q, r, m=m, ty=ty, captop=captop):
            right_edge = q + 1 >= len(m[r]) or not m[r][q + 1]
            k = ty + r - captop
            g = TITLE_GRAD[min(max(k, 0), len(TITLE_GRAD) - 1)]
            return 4 if right_edge else g
        draw_mask(out, T.outline(m), tx - 1, ty - 1, 13)
        draw_mask(out, m, tx, ty, fill)
    # PRESS START BUTTON: camada de preenchimento (degradê por linha) + camada de contorno 16 linhas
    # acima, que é a dilatação do preenchimento pelo núcleo PRESS_K menos o próprio preenchimento.
    y0, y1 = PRESS_FILL
    en, pt = spec["TITLE.Press"][0], spec["TITLE.Press"][1][0]
    segs = segment(im, 0, y0, W, y1, nchars(en))
    if len(segs) != nchars(en):
        warn.append(f"TITLE.Press: {len(segs)} letras")
    letters, xs = {}, []
    for c, sg in zip(en.replace(" ", ""), segs):
        letters.setdefault(c, sg)
        xs.append((sg["x0"], sg["x1"]))
    gaps = sorted(b2[0] - a2[1] for a2, b2 in zip(xs, xs[1:]))
    gap, space = gaps[len(gaps) // 2], gaps[-1]
    cx = (xs[0][0] + xs[-1][1]) / 2
    word, x = [], 0
    for c in pt:
        if c == " ":
            x += space - gap
            continue
        sg = letters[c]
        word.append((sg, x))
        x += (sg["x1"] - sg["x0"]) + gap
    left = round(cx - (x - gap) / 2)
    F = set()
    for sg, p in word:
        for r, row in enumerate(sg["bmp"]):
            for q, v in enumerate(row):
                if v:
                    F.add((sg["y0"] - y0 + r, left + p + q))
    O = {(a + dy, b + dx) for a, b in F for dx, dy in PRESS_K} - F
    for y in range(PRESS_OUT[0], y1):
        out[y] = [0] * W
    for a, b in F:
        out[y0 + a][b] = PRESS_GRAD[a]
    for a, b in O:
        if 0 <= b < W:
            out[PRESS_OUT[0] + 1 + a][b] = 1
    for y in range(H):
        for x in range(0, W, 2):
            buf[off + y * 100 + x // 2] = (out[y][x] & 15) | ((out[y][x + 1] & 15) << 4)
    previews["title"] = out


# ---------- PACK 23..27: títulos de capítulo (320x240 8bpp + CLUT de 256 cores) ----------
CH_KEYS = list(range(23, 28))
CH_MAXW = 300


def _pal(buf, off, n=256):
    import struct
    out = []
    for i in range(n):
        v = struct.unpack_from("<H", buf, off + 2 * i)[0]
        out.append(((v & 31) * 8, ((v >> 5) & 31) * 8, ((v >> 10) & 31) * 8))
    return out


def _lum(c):
    return (c[0] * 3 + c[1] * 6 + c[2]) // 10


def _line_baseline(text, segs):
    from saiyuki_glyphs import LOWER_X
    chars = [c for c in text if c != " "]
    bl = sorted(s["y1"] for c, s in zip(chars, segs) if c in LOWER_X) or \
        sorted(s["y1"] for c, s in zip(chars, segs) if c.isupper())
    return bl[len(bl) // 2]


def inpaint(rgb, M, iters=60):
    """Preenche os pixels de M: média ponderada dos vizinhos conhecidos nas 4 direções, depois difusão."""
    H, W = len(rgb), len(rgb[0])
    pts = [(y, x) for y in range(H) for x in range(W) if M[y][x]]
    for y, x in pts:
        acc, wsum = [0.0, 0.0, 0.0], 0.0
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            yy, xx, d = y + dy, x + dx, 1
            while 0 <= yy < H and 0 <= xx < W and M[yy][xx]:
                yy, xx, d = yy + dy, xx + dx, d + 1
            if 0 <= yy < H and 0 <= xx < W:
                w = 1.0 / d
                c = rgb[yy][xx]
                acc = [acc[i] + c[i] * w for i in range(3)]
                wsum += w
        if wsum:
            rgb[y][x] = [a / wsum for a in acc]
    for _ in range(iters):
        for y, x in pts:
            n = [rgb[yy][xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if 0 <= yy < H and 0 <= xx < W]
            rgb[y][x] = [sum(c[i] for c in n) / len(n) for i in range(3)]
    return pts


def build_chapters(buf, offs, spec, warn, previews, name_atlas):
    imgs = {}
    for k in CH_KEYS:
        o = offs[k]
        pal = _pal(buf, o + 320 * 240)
        L = [_lum(c) for c in pal]
        idx = [list(buf[o + y * 320:o + y * 320 + 320]) for y in range(240)]
        # faixas de texto: linhas com pixels claros (núcleo do texto)
        rows = [y for y in range(240) if sum(1 for v in idx[y] if L[v] >= 120) >= 2]
        bands = []
        for y in rows:
            if bands and y - bands[-1][1] <= 6:
                bands[-1][1] = y
            else:
                bands.append([y, y])
        if len(bands) != 2:
            warn.append(f"CH.{k}: {len(bands)} faixas de texto")
        # cores do texto: índices que só aparecem nas faixas
        inb = set(y for a, b in bands for y in range(a - 4, b + 6))
        cin, call = [0] * 256, [0] * 256
        for y in range(240):
            for v in idx[y]:
                call[v] += 1
                if y in inb:
                    cin[v] += 1
        tcol = {i for i in range(256) if call[i] and cin[i] / call[i] >= 0.97 and L[i] >= 40}
        T = [[0] * 320 for _ in range(240)]
        for a, b in bands:
            xs = [x for y in range(a, b + 1) for x in range(320) if L[idx[y][x]] >= 120]
            for y in range(a - 4, b + 6):
                for x in range(max(0, min(xs) - 3), min(320, max(xs) + 4)):
                    if idx[y][x] in tcol:
                        T[y][x] = 15
        imgs[k] = (o, pal, L, idx, bands, tcol, T)
    # As letras desta fonte cursiva se tocam, então o corte por componentes não é confiável aqui.
    # Atlas = fonte dos nomes de lugar (mesma fonte) na escala do capítulo; das imagens só os
    # glifos que saem isolados: dígitos, 'A' (Asura), 'J' (Journey's), 'T' (The Promised Land), 'O' (Overlord).
    lines = {}
    for k in CH_KEYS:
        o, pal, L, idx, bands, tcol, T = imgs[k]
        for (a, b), key in zip(bands, (f"CH.{k}", f"CH.{k}s")):
            en = spec[key][0]
            segs = segment(T, 0, a - 4, 320, b + 6, nchars(en))
            if len(segs) != nchars(en):
                warn.append(f"{key}: segmentação falhou em '{en}'")
            lines[key] = (a, b, segs)
    a, b, segs = lines["CH.27s"]                                  # "Asura": letras soltas
    bl = _line_baseline("Asura", segs)
    xh = sorted(bl - s["y0"] for s in segs[1:])[2]
    f = xh / name_atlas.xheight
    atlas = Atlas("chapter")
    for c in list(name_atlas.g):
        atlas.scaled_from(name_atlas, c, f)
    atlas.xheight, atlas.gap, atlas.space = xh, round(name_atlas.gap * f), round(name_atlas.space * f)
    own = [("CH.27s", "Asura", 0)] + [(f"CH.{k}", spec[f"CH.{k}"][0], -1) for k in range(24, 28)] + \
          [("CH.24s", "Journey's Companions", 0), ("CH.26s", "The Promised Land", 0), ("CH.25s", "Western Overlord", 7)]
    for key, en, i in own:
        a, b, segs = lines[key]
        bl = _line_baseline(en, segs)
        c = [ch for ch in en if ch != " "][i]
        s = segs[i]
        bmp = [[v for v in row] for row in s["bmp"]]
        w = s["x1"] - s["x0"]
        atlas.g[c] = {"bmp": bmp, "dy": s["y0"] - bl, "w": w, "adv": w + atlas.gap}
    fb = []
    # núcleo da sombra: deslocamentos em que o texto deslocado cai quase sempre em pixel escuro
    o, pal, L, idx, bands, tcol, T = imgs[23]
    Tset = {(y, x) for y in range(240) for x in range(320) if T[y][x]}
    K = [(0, 0)]
    for dy in range(-2, 5):
        for dx in range(-2, 5):
            S = {(y + dy, x + dx) for y, x in Tset} - Tset
            if S and sum(1 for y, x in S if L[idx[y][x]] < 26) / len(S) >= 0.85:
                K.append((dx, dy))
    for k in CH_KEYS:
        o, pal, L, idx, bands, tcol, T = imgs[k]
        Tset = {(y, x) for y in range(240) for x in range(320) if T[y][x]}
        sh = {(y + dy, x + dx) for y, x in Tset for dx, dy in K} - Tset
        dark = [idx[y][x] for y, x in sh if 0 <= y < 240 and 0 <= x < 320 and L[idx[y][x]] < 26]
        shadow = max(set(dark), key=dark.count) if dark else 0
        # apaga texto + sombra (com 1 px de folga) e reconstrói o fundo
        M = [[0] * 320 for _ in range(240)]
        for y, x in Tset | sh:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if 0 <= y + dy < 240 and 0 <= x + dx < 320:
                        M[y + dy][x + dx] = 1
        rgb = [[list(pal[v]) for v in row] for row in idx]
        pts = inpaint(rgb, M)
        bgcols = sorted({v for y in range(240) for x, v in enumerate(idx[y]) if not M[y][x] and v not in tcol})
        cache = {}
        out = [row[:] for row in idx]
        for y, x in pts:
            c = tuple(round(v) for v in rgb[y][x])
            if c not in cache:
                cache[c] = min(bgcols, key=lambda i: sum((pal[i][j] - c[j]) ** 2 for j in range(3)))
            out[y][x] = cache[c]
        # redesenha cada linha na mesma linha de base, centrada como a original
        for key in (f"CH.{k}", f"CH.{k}s"):
            a, b, segs = lines[key]
            en = spec[key][0]
            bl = _line_baseline(en, segs)
            cx = (segs[0]["x0"] + segs[-1]["x1"]) / 2
            rowc = {}
            for y in range(a - 4, b + 6):
                v = [idx[y][x] for x in range(320) if T[y][x] and L[idx[y][x]] >= 100]
                if v:
                    rowc[y] = max(set(v), key=v.count)
            t, kw = pick(atlas, spec[key][1], key, warn, maxw=CH_MAXW, fallbacks=fb)
            if not t:
                continue
            canvas = [[0] * 320 for _ in range(240)]
            atlas.draw(canvas, t, cx, bl, **kw)
            N = {(y, x) for y in range(240) for x in range(320) if canvas[y][x] >= 7}
            for y, x in {(y + dy, x + dx) for y, x in N for dx, dy in K} - N:
                if 0 <= y < 240 and 0 <= x < 320:
                    out[y][x] = shadow
            ys = sorted(rowc)
            for y, x in N:
                near = min(ys, key=lambda r: abs(r - y))
                out[y][x] = rowc[near]
        for y in range(240):
            buf[o + y * 320:o + y * 320 + 320] = bytes(out[y])
        previews.setdefault("chapters", []).append((pal, out))
    return atlas, K


# ---------- STARTUP.GRP: "Select Character" (320x240 8bpp no início, CLUT em 0x12C00) ----------
SEL_PERIOD = 64      # o fundo ornamentado se repete a cada 64 px na horizontal


def build_select(spec, warn, previews, atlas, K):
    src = bytearray(open(os.path.join(SRC, "STARTUP.GRP"), "rb").read())
    pal = _pal(src, 0x12C00)
    L = [_lum(c) for c in pal]
    idx = [list(src[y * 320:y * 320 + 320]) for y in range(240)]
    gold = lambda v: pal[v][0] - pal[v][2] > 50 and L[v] >= 70
    rows = [y for y in range(0, 70) if sum(1 for v in idx[y] if gold(v) and L[v] >= 150) >= 2]
    a, b = rows[0], rows[-1]
    Tset = {(y, x) for y in range(a - 3, b + 5) for x in range(320) if gold(idx[y][x])}
    sh = {(y + dy, x + dx) for y, x in Tset for dx, dy in K} - Tset
    dark = [idx[y][x] for y, x in sh if L[idx[y][x]] < 40]
    shadow = max(set(dark), key=dark.count)
    M = [[0] * 320 for _ in range(240)]
    for y, x in Tset | sh:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                M[y + dy][x + dx] = 1
    rgb = [[list(pal[v]) for v in row] for row in idx]
    est = inpaint(rgb, M, iters=30)
    out = [row[:] for row in idx]
    for y, x in est:
        cands = [x + k * SEL_PERIOD for k in (-4, -3, -2, -1, 1, 2, 3, 4)
                 if 0 <= x + k * SEL_PERIOD < 320 and not M[y][x + k * SEL_PERIOD]]
        if cands:
            e = rgb[y][x]
            best = min(cands, key=lambda c: sum((pal[idx[y][c]][i] - e[i]) ** 2 for i in range(3)))
            out[y][x] = idx[y][best]
    # redesenha na mesma linha de base e centro
    T = [[15 if (y, x) in Tset else 0 for x in range(320)] for y in range(240)]
    en = spec["SEL"][0]
    segs = segment(T, 0, a - 3, 320, b + 5, nchars(en))
    bl = _line_baseline(en, segs)
    chars = [c for c in en if c != " "]
    xh = sorted(bl - s["y0"] for c, s in zip(chars, segs) if c in "eacr")
    xh = xh[len(xh) // 2]
    sel = Atlas("select")
    f = xh / atlas.xheight
    for c in list(atlas.g):
        sel.scaled_from(atlas, c, f)
    sel.xheight, sel.gap, sel.space = xh, round(atlas.gap * f), round(atlas.space * f)
    sel.g["S"] = {"bmp": segs[0]["bmp"], "dy": segs[0]["y0"] - bl, "w": segs[0]["x1"] - segs[0]["x0"],
                  "adv": segs[0]["x1"] - segs[0]["x0"] + sel.gap}
    cx = (segs[0]["x0"] + segs[-1]["x1"]) / 2
    rowc = {}
    for y in range(a - 3, b + 5):
        v = [idx[y][x] for x in range(320) if (y, x) in Tset and L[idx[y][x]] >= 120]
        if v:
            rowc[y] = max(set(v), key=v.count)
    t, kw = pick(sel, spec["SEL"][1], "SEL", warn, maxw=CH_MAXW)
    if t:
        canvas = [[0] * 320 for _ in range(240)]
        sel.draw(canvas, t, cx, bl, **kw)
        N = {(y, x) for y in range(240) for x in range(320) if canvas[y][x] >= 7}
        for y, x in {(y + dy, x + dx) for y, x in N for dx, dy in K} - N:
            out[y][x] = shadow
        ys = sorted(rowc)
        for y, x in N:
            out[y][x] = rowc[min(ys, key=lambda r: abs(r - y))]
    for y in range(240):
        src[y * 320:y * 320 + 320] = bytes(out[y])
    previews["select"] = (pal, out)
    return src


# ---------- SPRITE.GRP: HUD de batalha (424x272 4bpp + 13 CLUTs; VRAM (854,0)) ----------
SP_W, SP_H = 424, 272
SP_ROWS = [(16, "WAR MGC SPD LUCK OFF DEF MO MD MOVE WPN"), (32, "RNG AREA EFF SPC HEAL ABS ACC COND")]
SP_X0, SP_CELL = 168, 24          # siglas em células 24x16; letra 5x9 (preenchimento 14) começa 4 linhas abaixo
SP_FILL = 14
# letras desenhadas à mão no mesmo estilo (o sprite não tem T, Q, nem L/O estreitos)
SP_HAND = {
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "L4": ["#...", "#...", "#...", "#...", "#...", "#...", "#...", "#...", "####"],
    "O4": [".##.", "#..#", "#..#", "#..#", "#..#", "#..#", "#..#", "#..#", ".##."],
    "U4": ["#..#", "#..#", "#..#", "#..#", "#..#", "#..#", "#..#", "#..#", ".##."],
}
SP_MISS = (72, 160, 96, 168)      # barra "MISS": letras de 6 linhas (índice 4) com sombra
SP_ERR = {"E": ["####", "#...", "###.", "#...", "#...", "####"],
          "R": ["###.", "#..#", "###.", "#.#.", "#..#", "#..#"],
          "O": [".##.", "#..#", "#..#", "#..#", "#..#", ".##."]}


def _bits(rows):
    return [[1 if ch == "#" else 0 for ch in r] for r in rows]


def _learn_edges(im, boxes, isfill):
    """Tabela vizinhança 3x3 (bits de preenchimento) -> índice, para pixels que não são preenchimento."""
    from collections import Counter
    tab = {}
    for x0, y0, x1, y1 in boxes:
        for y in range(y0, y1):
            for x in range(x0, x1):
                if isfill(im[y][x]):
                    continue
                k = tuple(1 if 0 <= y + dy < len(im) and 0 <= x + dx < len(im[0]) and isfill(im[y + dy][x + dx]) else 0
                          for dy in (-1, 0, 1) for dx in (-1, 0, 1))
                tab.setdefault(k, Counter())[im[y][x]] += 1
    return {k: c.most_common(1)[0][0] for k, c in tab.items()}


def _apply_edges(out, F, box, tab, bg=lambda x, y: 0):
    x0, y0, x1, y1 = box
    keys = list(tab)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if (x, y) in F:
                continue
            k = tuple(1 if (x + dx, y + dy) in F else 0 for dy in (-1, 0, 1) for dx in (-1, 0, 1))
            if not any(k):
                out[y][x] = bg(x, y)
                continue
            if k not in tab:
                k = min(keys, key=lambda q: sum(a != b for a, b in zip(q, k)))
            out[y][x] = tab[k]


def _sp_word(font, word, maxw):
    """Escolhe variantes (larga/estreita) para caber em maxw; devolve lista de máscaras."""
    acc = {"Á": "A"}
    pick_ = []
    for c in word:
        base = acc.get(c, c)
        vs = sorted(font[base].items(), reverse=True)
        pick_.append([c, vs, 0])
    width = lambda: sum(p[1][p[2]][0] for p in pick_) + len(pick_) - 1
    while width() > maxw:
        cand = [p for p in pick_ if p[2] + 1 < len(p[1])]
        if not cand:
            return None
        cand[0][2] += 1
    out = []
    for c, vs, i in pick_:
        m = [r[:] for r in vs[i][1]]
        out.append((c, m))
    return out


def _medal(out, im, box, captop, bgx, text, warn):
    """Faixa 'Medal' (SPRITE e CARD): letras de miolo 1, contorno 5 e sombra 3 à direita; fundo = cor da linha."""
    import saiyuki_ttf as T
    mx0, my0, mx1, my1 = box
    m, top, capt = T.mask(text, "tahomabd.ttf", 12, cap=9)
    w = len(m[0])
    if w + 4 > mx1 - mx0:
        warn.append(f"'{text}' tem {w} px (faixa {mx1 - mx0})")
    tx, ty = mx0 + (mx1 - mx0 - w) // 2, captop + capt - top
    for y in range(my0, my1):
        for x in range(mx0, mx1):
            out[y][x] = im[y][bgx]
    F = {(tx + q, ty + r) for r, row in enumerate(m) for q, v in enumerate(row) if v}
    for (fx, fy) in F:
        out[fy][fx] = 1
    for (fx, fy) in F:
        for dx, dy in ((1, 0), (1, 1), (0, 1), (-1, -1), (0, -1), (1, -1), (-1, 0), (-1, 1), (2, 0)):
            p = (fx + dx, fy + dy)
            if p not in F and my0 <= p[1] < my1:
                out[p[1]][p[0]] = 3 if (dx, dy) == (1, 0) else 5


def _dil(M):
    return {(x + dx, y + dy) for (x, y) in M for dx in (-1, 0, 1) for dy in (-1, 0, 1)}


def _depth(M):
    """Profundidade (8-vizinhança) de cada pixel da máscara: 1 = borda."""
    d, cur, k = {}, set(M), 1
    while cur:
        edge = {p for p in cur if any((p[0] + dx, p[1] + dy) not in cur for dx in (-1, 0, 1) for dy in (-1, 0, 1))}
        for p in edge:
            d[p] = k
        cur -= edge
        k += 1
    return d


def _script_mask(text, fname, px_h, maxw, angle=0):
    """Máscara (conjunto de pontos) de texto TTF com altura <= px_h e largura <= maxw, opcionalmente girada."""
    from PIL import Image, ImageDraw, ImageFont
    S = 4
    path = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", fname)
    for size in range(80, 6, -1):
        f = ImageFont.truetype(path, size * S)
        l, t, r, b = f.getbbox(text)
        if (b - t) / S <= px_h and (r - l) / S <= maxw:
            break
    img = Image.new("L", (r - l + 8 * S, b - t + 8 * S))
    ImageDraw.Draw(img).text((4 * S - l, 4 * S - t), text, font=f, fill=255)
    if angle:
        img = img.rotate(-angle, resample=Image.BICUBIC, expand=True)
    img = img.resize((img.width // S, img.height // S), Image.BOX)
    return {(x, y) for y in range(img.height) for x in range(img.width) if img.getpixel((x, y)) >= 110}


def _script(out, im, box, inkset, text, fname, grow, ring=None, bgset=None, angle=0, by_row=False,
            learn=None, px_h=None, maxw=None, center=None, erase_all=False, keep_far0=0, seed=7):
    """Troca um texto estilizado: aprende a cor por profundidade (ou por linha) do original, apaga
    (textura amostrada ao redor) e desenha o novo texto com a mesma receita."""
    import random
    from collections import Counter
    rnd = random.Random(seed)
    x0, y0, x1, y1 = box
    H, W = len(im), len(im[0])
    M0 = {(x, y) for y in range(y0, y1) for x in range(x0, x1) if im[y][x] in inkset}
    L0 = {p for p in M0 if learn is None or im[p[1]][p[0]] in learn}
    near0 = set()
    if keep_far0:
        Z = {(x, y) for y in range(max(0, y0 - 4), min(H, y1 + 4)) for x in range(max(0, x0 - 4), min(W, x1 + 4))
             if im[y][x] == 0}
        for _ in range(keep_far0):
            Z = _dil(Z)
        near0 = Z
    R0 = set()
    if ring is not None:
        cand = M0
        for _ in range(2):
            cand = _dil(cand)
        R0 = {p for p in cand - M0 if 0 <= p[0] < W and 0 <= p[1] < H and im[p[1]][p[0]] in ring and p not in near0}
    top0, bot0 = min(y for _, y in L0), max(y for _, y in L0)
    h0 = bot0 - top0 + 1
    dep0 = _depth(M0)
    dist = {}
    for p in L0:
        key = (p[1] - top0) * 12 // h0 if by_row else dep0[p]
        dist.setdefault(key, Counter())[im[p[1]][p[0]]] += 1
    rdist = Counter(im[y][x] for x, y in R0 if (x - 1, y) in M0 or (x + 1, y) in M0 or (x, y - 1) in M0
                    or (x, y + 1) in M0) or Counter({1: 1})
    if center is None:
        center = ((min(x for x, _ in M0) + max(x for x, _ in M0)) / 2, (top0 + bot0) / 2)
    E = M0 | R0
    if erase_all:
        E |= {(x, y) for y in range(y0, y1) for x in range(x0, x1)}
    for (x, y) in E:
        if bgset is None:
            out[y][x] = 0
            continue
        for k in range(400):
            r = 2 + k // 25
            qx, qy = x + rnd.randint(-r, r), y + rnd.randint(-r, r)
            if (qx, qy) not in E and 0 <= qy < H and 0 <= qx < W and im[qy][qx] in bgset:
                out[y][x] = im[qy][qx]
                break
    # novo texto
    core = _script_mask(text, fname, (px_h or h0) - 2 * grow, (maxw or (x1 - x0)) - 2 * grow, angle)
    M = core
    for _ in range(grow):
        M = _dil(M)
    mx = (min(x for x, _ in M) + max(x for x, _ in M)) / 2
    my = (min(y for _, y in M) + max(y for _, y in M)) / 2
    dx, dy = round(center[0] - mx), round(center[1] - my)
    M = {(x + dx, y + dy) for x, y in M}
    pick = lambda c: c.most_common(1)[0][0]
    if ring is not None:
        for (x, y) in _dil(M) - M:
            if 0 <= x < W and 0 <= y < H:
                out[y][x] = pick(rdist)
    dep = _depth(M)
    top, bot = min(y for _, y in M), max(y for _, y in M)
    keys = sorted(dist)
    for (x, y) in M:
        if not (0 <= x < W and 0 <= y < H):
            continue
        k = (y - top) * 12 // (bot - top + 1) if by_row else dep[(x, y)]
        k = min(keys, key=lambda q: abs(q - k))
        out[y][x] = pick(dist[k])
    return (min(x for x, _ in M), max(x for x, _ in M), top, bot)


CARD_W, CARD_H = 512, 256


def build_card(spec, warn, previews):
    """CARD.GRP (minijogo de cartas): 512x256 4bpp + CLUTs em 0x10000."""
    import saiyuki_ttf as T
    src = bytearray(open(os.path.join(SRC, "CARD.GRP"), "rb").read())
    im = load4(src, 0, CARD_W, CARD_H)
    out = [row[:] for row in im]
    sp = lambda k: spec[k][1][0]
    # faixa "Medal" (mesmo desenho do SPRITE, 8 linhas acima e 62 px à esquerda)
    _medal(out, im, (4, 192, 70, 204), 194, 8, sp("CD.Medal"), warn)
    # botão "Dealer": traço 2 px (1 e 2 na direita), contorno 4, fundo 3 com moldura 1
    bx0, bx1 = 15, 60
    bg = {y: (im[y][14] if 222 <= y <= 229 else 0) for y in range(218, 231)}
    for y in range(218, 231):
        for x in range(bx0, bx1):
            out[y][x] = bg[y]
    m, top, capt = T.mask(sp("CD.Dealer"), "arialbd.ttf", 12, cap=9)
    w = len(m[0])
    if w + 2 > bx1 - bx0 + 4:
        warn.append(f"CD.Dealer: {w} px")
    tx, ty = (bx0 + bx1) // 2 - w // 2, 220 + capt - top
    F = {(tx + q, ty + r) for r, row in enumerate(m) for q, v in enumerate(row) if v}
    for (x, y) in _dil(F) - F:
        out[y][x] = 4
    for (x, y) in F:
        out[y][x] = 2 if (x + 1, y) not in F else 1
    # painel "Points / Dealer / You"
    T9 = {(x, y) for y in range(188, 204) for x in range(300, 364) if im[y][x] in (2, 5, 8)}
    for (x, y) in T9:
        out[y][x] = 9 if (x * 7 + y * 3) % 10 < 7 else 6
    m, top, capt = T.mask(sp("CD.Points"), "arialbd.ttf", 12, cap=10)
    w = len(m[0])
    if w + 2 > 60:
        warn.append(f"CD.Points: {w} px")
    tx, ty = 332 - w // 2, 192 + capt - top
    F = {(tx + q, ty + r) for r, row in enumerate(m) for q, v in enumerate(row) if v}
    for (x, y) in _dil(F) - F:
        out[y][x] = 8
    for (x, y) in F:
        out[y][x] = 2 if (x - 1, y) not in F or (x, y - 1) not in F else 5
    for key, (ly0, ly1, captop) in (("CD.Dealer2", (212, 224, 213)), ("CD.You", (232, 244, 233))):
        for y in range(ly0, ly1):
            for x in range(300, 352):
                if im[y][x] in (1, 4, 10):
                    out[y][x] = 7
        m, top, capt = T.mask(sp(key), "tahoma.ttf", 12, cap=9)
        tx, ty = 301, captop + capt - top
        F = {(tx + q, ty + r) for r, row in enumerate(m) for q, v in enumerate(row) if v}
        for (x, y) in {(x + a, y + b) for x, y in F for a, b in ((1, 0), (0, 1), (1, 1))} - F:
            out[y][x] = 4
        for (x, y) in F:
            out[y][x] = 1
    # textos cursivos
    _script(out, im, (112, 198, 200, 222), set(range(2, 16)), sp("CD.Deal"), "segoepr.ttf", 1,
            ring={1}, by_row=True, erase_all=True, maxw=88)
    _script(out, im, (400, 192, 487, 221), {2, 6, 12, 13, 14}, sp("CD.Win"), "segoeprb.ttf", 0,
            ring={11}, bgset={1, 3, 4, 5, 7, 8, 9, 10, 15}, px_h=29, maxw=94, center=(443, 206))
    _script(out, im, (406, 88, 492, 144), {1, 2, 3, 4, 5, 7, 9}, sp("CD.Lose"), "segoeprb.ttf", 0,
            ring={12, 6}, bgset={8, 10, 11, 13, 14, 15}, learn={2, 4}, angle=24, px_h=26, maxw=74,
            center=(449, 116), keep_far0=3)
    store4(src, 0, out)
    previews["card"] = out
    return src


def build_sprite(spec, warn, previews):
    import saiyuki_ttf as T
    src = bytearray(open(os.path.join(SRC, "SPRITE.GRP"), "rb").read())
    im = load4(src, 0, SP_W, SP_H)
    out = [row[:] for row in im]
    isf = lambda v: v == SP_FILL
    # fonte 5x9 das siglas (+ o PRICE, que usa a mesma fonte em versão estreita)
    font = {}

    def harvest(x0, y0, x1, word):
        cols = [x for x in range(x0, x1) if any(isf(im[y][x]) for y in range(y0 + 4, y0 + 13))]
        runs = []
        for x in cols:
            if runs and x == runs[-1][1] + 1:
                runs[-1][1] = x
            else:
                runs.append([x, x])
        if len(runs) != len(word):
            warn.append(f"SPRITE: '{word}' com {len(runs)} letras")
            return
        for c, (a, b) in zip(word, runs):
            m = [[1 if isf(im[y][x]) else 0 for x in range(a, b + 1)] for y in range(y0 + 4, y0 + 13)]
            font.setdefault(c, {}).setdefault(b - a + 1, m)
    for y0, txt in SP_ROWS:
        for i, w in enumerate(txt.split()):
            harvest(SP_X0 + SP_CELL * i, y0, SP_X0 + SP_CELL * (i + 1), w)
    harvest(166, 144, 193, "PRICE")
    for k, rows in SP_HAND.items():
        font.setdefault(k[0], {})[len(rows[0])] = _bits(rows)
    tabs = {y0: _learn_edges(im, [(SP_X0, y0, SP_X0 + SP_CELL * 10, y0 + 16)], isf) for y0, _ in SP_ROWS}

    def put_word(word, x0, y0, x1, tab, maxw, top=4):
        ms = _sp_word(font, word, maxw)
        if not ms:
            warn.append(f"SPRITE: '{word}' não cabe em {maxw} px")
            return
        w = sum(len(m[0]) for _, m in ms) + len(ms) - 1
        x = x0 + (x1 - x0 - w + 1) // 2
        F = set()
        for c, m in ms:
            for r, row in enumerate(m):
                for q, v in enumerate(row):
                    if v:
                        F.add((x + q, y0 + top + r))
            if c == "Á":
                F |= {(x + len(m[0]) // 2 + 1, y0 + top - 3), (x + len(m[0]) // 2, y0 + top - 2)}
            if c == "Ç":
                F |= {(x + 2, y0 + top + 9), (x + 1, y0 + top + 10)}
            x += len(m[0]) + 1
        for (fx, fy) in F:
            out[fy][fx] = SP_FILL
        _apply_edges(out, F, (x0, y0, x1, y0 + 16), tab)
    for y0, txt in SP_ROWS:
        for i, w in enumerate(txt.split()):
            pt = spec.get(f"SP.{w}", (w, [w]))[1][0]
            if pt != w:
                x0 = SP_X0 + SP_CELL * i
                put_word(pt, x0, y0, x0 + SP_CELL, tabs[y0], SP_CELL - 2)
    # PRICE -> PREÇO (mesma fonte; a moldura começa em x=193)
    pt = spec["SP.PRICE"][1][0]
    font["Ç"] = font["C"]
    put_word(pt, 166, 144, 192, tabs[16], 24)
    # "Level Up!" grande (contorno 11, degradê por linha) e os 5 pequenos (sem contorno)
    big = (312, 64, 367, 76)
    lu = spec["SP.LevelUp"][1][0]

    def ttf_grad(box, text, fnt, cap, captop, outline=None, bolden=0, track=0):
        x0, y0, x1, y1 = box
        grad = {}
        for y in range(y0, y1):
            v = [im[y][x] for x in range(x0, x1) if im[y][x] and im[y][x] != outline]
            if v:
                grad[y] = max(set(v), key=v.count)
        m, top, capt = T.mask(text, fnt, 12, cap=cap, bolden=bolden, track=track)
        w = len(m[0])
        if w > x1 - x0 - 2:
            warn.append(f"SPRITE: '{text}' tem {w} px (máx {x1 - x0 - 2})")
        tx = x0 + (x1 - x0 - w) // 2
        ty = captop + capt - top
        for y in range(y0, y1):
            for x in range(x0, x1):
                out[y][x] = 0
        if outline is not None:
            draw_mask(out, T.outline(m), tx - 1, ty - 1, outline)
        ys = sorted(grad)
        for r, row in enumerate(m):
            for q, v in enumerate(row):
                Y = ty + r
                if v and y0 <= Y < y1:
                    out[Y][tx + q] = grad[min(ys, key=lambda a: abs(a - Y))]
    ttf_grad(big, spec["SP.LevelUpBig"][1][0], "tahomabd.ttf", 8, 65, outline=11, track=1)
    for y in range(160, 230):
        if im[y][12] in (12, 13) and im[y - 1][12] == 0:    # topo do 'L' de cada "Level Up!" pequeno
            ttf_grad((12, y, 62, y + 9), lu, "tahomabd.ttf", 7, y)
    # MISS -> ERRO: barra de fundo 1, letra 4, sombra aprendida
    x0, y0, x1, y1 = SP_MISS
    isf4 = lambda v: v in (3, 4)
    tab = _learn_edges(im, [(x0 + 1, y0 + 1, x1, y1 - 1)], isf4)
    word = spec["SP.MISS"][1][0]
    F = set()
    x = x0 + 1
    for c in word:
        m = _bits(SP_ERR[c])
        for r, row in enumerate(m):
            for q, v in enumerate(row):
                if v:
                    F.add((x + q, y0 + 1 + r))
        x += len(m[0]) + 2
    for (fx, fy) in F:
        out[fy][fx] = 4
    _apply_edges(out, F, (x0 + 1, y0 + 1, x1, y1 - 1), tab, bg=lambda x, y: 1)
    _medal(out, im, (66, 200, 132, 212), 202, 70, spec["SP.Medal"][1][0], warn)
    # botões "Were Level"/"Were Exp": corpo = valor mais comum de cada linha; texto claro com contorno 1
    from saiyuki_glyphs import components
    runs = []                                    # os dois botões se tocam: separa pela borda de cima (linha 240)
    for x in range(160, SP_W):
        if im[240][x] == 1:
            if runs and x == runs[-1][1] + 1:
                runs[-1][1] = x
            else:
                runs.append([x, x])
    btn = [(240, a - 1, b + 1, 255) for a, b in runs if b - a > 40]
    for (by0, bx0, bx1, by1), key in zip(btn, ("SP.WereLevel", "SP.WereExp")):
        ix0, ix1 = bx0 + 8, bx1 - 4
        for y in range(by0 + 3, by1 - 2):
            vals = [im[y][x] for x in range(ix0, ix1)]
            mode = max(set(vals), key=vals.count)
            for x in range(ix0, ix1):
                out[y][x] = mode
        txt = spec[key][1][0]
        m, top, capt = T.mask(txt, "tahoma.ttf", 11, cap=8)
        w = len(m[0])
        if w + 2 > ix1 - ix0:
            warn.append(f"{key}: '{txt}' tem {w} px (botão {ix1 - ix0})")
        tx = (ix0 + ix1) // 2 - w // 2
        ty = by0 + 3 + capt - top
        draw_mask(out, T.outline(m), tx - 1, ty - 1, 1)
        draw_mask(out, m, tx, ty, 15)
    store4(src, 0, out)
    previews["sprite"] = out
    return src


# ---------- PACK 30/32/34/36: rótulos do mapa-múndi (512x256 4bpp) ----------
# Células de 64x24 a partir de y=48 (só x<256); contorno 1 px de índice 15. As CLUTs dos rótulos são rampas
# (1 = mais claro ... 11 = mais escuro, 12-15 = contorno): miolo novo em degradê vertical, borda mais escura.
WM_SHEETS = (30, 32, 34, 36)
WM_FONTS = (("tahomabd.ttf", 9, 0), ("tahomabd.ttf", 8, 0), ("segoeuib.ttf", 8, 0), ("segoeuib.ttf", 8, -1))
WM_W = 62
# rodapé "List": esqueleto (índice 4), sombra 8 em x+1 e 12 em (2,0),(1,1),(2,1); faixa até x=115
FOOT_Y, FOOT_X1 = 243, 116
FOOT_A = ["01110", "00001", "01111", "10001", "10001", "01111"]   # 'a' de 5x6 (linhas 245..250)


def _wm_mask(text, fnt, cap, track=0):
    import saiyuki_ttf as T
    m, top, capt = T.mask(text, fnt, 12, cap=cap, track=track)
    return T.shear(m), top, capt


def _wm_layout(text, fonts=WM_FONTS):
    """(fonte, linhas) na primeira fonte em que cabe em 1 ou 2 linhas de WM_W px."""
    words = text.split(" ")
    for fnt, cap, track in fonts:
        wid = lambda s: len(_wm_mask(s, fnt, cap, track)[0][0])
        if wid(text) <= WM_W:
            return (fnt, cap, track), [text]
        best = None
        for i in range(1, len(words)):
            a, b = " ".join(words[:i]), " ".join(words[i:])
            w = max(wid(a), wid(b))
            if w <= WM_W and (best is None or w < best[0]):
                best = (w, [a, b])
        if best:
            return (fnt, cap, track), best[1]
    return None, None


def build_worldmap(buf, offs, spec, warn, previews):
    import saiyuki_ttf as T
    for k in WM_SHEETS:
        o = offs[k]
        im = load4(buf, o, 512, 256)
        out = [row[:] for row in im]
        for key in [q for q in spec if q.startswith(f"WM.{k}.")]:
            c, r = map(int, key.split(".")[2:4])
            x0, y0 = 64 * c, 48 + 24 * r
            if not any(im[y][x] for y in range(y0, y0 + 24) for x in range(x0, x0 + 64)):
                warn.append(f"{key}: célula vazia")
                continue
            fl = None
            for fi in range(len(WM_FONTS)):          # fonte maior primeiro; dentro dela, a 1ª alternativa que cabe
                for alt in spec[key][1]:
                    f, lines = _wm_layout(alt, WM_FONTS[fi:fi + 1])
                    if f:
                        fl = (f, lines)
                        break
                if fl:
                    break
            if not fl:
                warn.append(f"{key}: '{spec[key][1][0]}' não cabe em 2 linhas de {WM_W} px")
                continue
            (fnt, cap, track), lines = fl
            for y in range(y0, y0 + 24):
                for x in range(x0, x0 + 64):
                    out[y][x] = 0
            lasts = [y0 + 16] if len(lines) == 1 else [y0 + 9, y0 + 20]
            for line, last in zip(lines, lasts):
                m, top, capt = _wm_mask(line, fnt, cap, track)
                w = len(m[0])
                tx, ty = x0 + 32 - w // 2, last + 1 - top
                for yy, row in enumerate(T.outline(m)):
                    for xx, v in enumerate(row):
                        Y, X = ty - 1 + yy, tx - 1 + xx
                        if v and y0 <= Y < y0 + 24 and x0 <= X < x0 + 64 and not out[Y][X]:
                            out[Y][X] = 15
                h = len(m)
                for yy, row in enumerate(m):
                    for xx, v in enumerate(row):
                        Y, X = ty + yy, tx + xx
                        if v and y0 <= Y < y0 + 24 and x0 <= X < x0 + 64:
                            # rampa: 1 = mais claro; degradê de cima para baixo e borda 2 tons mais escura
                            edge = any(not (0 <= yy + dy < h and 0 <= xx + dx < len(row) and m[yy + dy][xx + dx])
                                       for dx, dy in ((1, 0), (0, 1)))
                            out[Y][X] = min(11, 1 + (yy * 4) // max(1, h - 1) + (2 if edge else 0))
        # rodapé: "List" -> "Lista" (acrescenta o 'a' depois do 't', 1 px de vão)
        if "WM.List" in spec and spec["WM.List"][1][0] == "Lista":
            S = {(x, y) for y in range(240, 254) for x in range(86, FOOT_X1) if im[y][x] == 4}
            ax = max(x for x, y in S) + 2
            for r, row in enumerate(FOOT_A):
                for q, ch in enumerate(row):
                    if ch == "1":
                        S.add((ax + q, 245 + r))
            E = {(x + 1, y) for x, y in S} - S
            C = {(x + dx, y + dy) for x, y in S for dx, dy in ((2, 0), (1, 1), (2, 1))} - S - E
            for y in range(240, 254):
                for x in range(86, FOOT_X1):
                    if out[y][x] in (4, 8, 12):
                        out[y][x] = 0
            for pts, v in ((C, 12), (E, 8), (S, 4)):
                for x, y in pts:
                    if 86 <= x < FOOT_X1:
                        out[y][x] = v
        store4(buf, o, out)
        previews.setdefault("worldmap", []).append([row[:256] for row in out])


def big_gradient(im):
    """Brilho do degradê por coluna na palavra grande: máximo numa janela, lacunas interpoladas."""
    y0, y1 = WP_BIG
    cols = [max(im[y][x] for y in range(y0, y1)) for x in range(256)]
    G = [max(cols[max(0, x - 4):x + 5]) for x in range(256)]
    xs = [x for x in range(256) if G[x]]
    if not xs:
        return [15] * 256
    for x in range(256):
        if not G[x]:
            lo = max([p for p in xs if p < x], default=None)
            hi = min([p for p in xs if p > x], default=None)
            if lo is None:
                G[x] = G[hi]
            elif hi is None:
                G[x] = G[lo]
            else:
                G[x] = round(G[lo] + (G[hi] - G[lo]) * (x - lo) / (hi - lo))
    return [max(1, v) for v in G]


def reps0(key_of, n=0):
    return key_of.index(n)


# ---------- STNAME ----------
def build_stname(spec, warn):
    src = open(os.path.join(SRC, "STNAME.GRP"), "rb").read()
    imgs = {k: load4(src, ST_HDR + k * ST_ENTRY) for k in range(1, 62)}
    name = Atlas("name")
    sub = Atlas("sub")
    for k, im in imgs.items():
        en = spec[f"ST.{k}"][0]
        if not name.add_line(en, segment(im, 0, ST_MAIN[0], 256, ST_MAIN[1], nchars(en))):
            warn.append(f"ST.{k}: segmentação falhou em '{en}'")
        if f"ST.{k}s" in spec:
            en2 = spec[f"ST.{k}s"][0]
            if not sub.add_line(en2, segment(im, 0, ST_SUB[0], 256, ST_SUB[1], nchars(en2))):
                warn.append(f"ST.{k}s: segmentação falhou em '{en2}'")
    name.finish()
    sub.finish()
    return src, imgs, name, sub


def finish_stname(spec, warn, previews, state, obj_atlas):
    src, imgs, name, sub = state
    buf = bytearray(src)
    for k, im in imgs.items():
        out = [row[:] for row in im]
        en = spec[f"ST.{k}"][0]
        bl = baseline_of(name, im, *ST_MAIN, en)
        t, kw = pick(name, spec[f"ST.{k}"][1], f"ST.{k}", warn,
                     fallbacks=[(obj_atlas, name.xheight / obj_atlas.xheight)])
        clear(out, *ST_MAIN)
        if t:
            name.draw(out, t, 128, bl, **kw)
        if f"ST.{k}s" in spec:
            en2 = spec[f"ST.{k}s"][0]
            bl2 = baseline_of(sub, im, *ST_SUB, en2)
            t2, kw2 = pick(sub, spec[f"ST.{k}s"][1], f"ST.{k}s", warn,
                           fallbacks=[(obj_atlas, sub.xheight / obj_atlas.xheight)])
            clear(out, *ST_SUB)
            if t2:
                sub.draw(out, t2, 128, bl2, **kw2)
        store4(buf, ST_HDR + k * ST_ENTRY, out)
        previews.setdefault("stname", []).append(out)
    return buf


def save_preview(path, imgs, rows=(0, 160), cols=4):
    from PIL import Image
    h = rows[1] - rows[0]
    n = len(imgs)
    sheet = Image.new("L", (256 * cols, h * ((n + cols - 1) // cols)))
    for i, im in enumerate(imgs):
        ox, oy = (i % cols) * 256, (i // cols) * h
        for y in range(h):
            for x in range(256):
                v = im[rows[0] + y][x]
                sheet.putpixel((ox + x, oy + y), v * 17 if v else (50 if x == 0 or y == 0 else 0))
    sheet.save(path)


def main():
    a = sys.argv[1:]
    if not a or a[0] != "build":
        print(__doc__)
        return
    prev = a[a.index("--preview") + 1] if "--preview" in a else None
    spec = read_spec()
    warn, previews = [], {}
    st = build_stname(spec, warn)
    wp = build_wpname(spec, warn, previews)
    name_atlas, obj_atlas = st[2], wp[3]
    os.makedirs(OUT, exist_ok=True)
    out = finish_wpname(spec, warn, previews, wp, name_atlas)
    build_results(out, spec, warn, previews, name_atlas)
    open(os.path.join(OUT, "WPNAME.GRP"), "wb").write(out)
    out = finish_stname(spec, warn, previews, st, obj_atlas)
    open(os.path.join(OUT, "STNAME.GRP"), "wb").write(out)
    offs, dims = pack_table()
    pack = bytearray(open(os.path.join(SRC, "PACK.GRP"), "rb").read())
    build_title(pack, offs[2], spec, warn, previews)
    ch_atlas, ch_k = build_chapters(pack, offs, spec, warn, previews, name_atlas)
    build_worldmap(pack, offs, spec, warn, previews)
    open(os.path.join(OUT, "PACK.GRP"), "wb").write(pack)
    open(os.path.join(OUT, "STARTUP.GRP"), "wb").write(build_select(spec, warn, previews, ch_atlas, ch_k))
    open(os.path.join(OUT, "SPRITE.GRP"), "wb").write(build_sprite(spec, warn, previews))
    open(os.path.join(OUT, "CARD.GRP"), "wb").write(build_card(spec, warn, previews))
    for w in warn:
        print("AVISO", w)
    if prev:
        os.makedirs(prev, exist_ok=True)
        save_preview(os.path.join(prev, "wpname.png"), previews["wpname"], (0, 160), 4)
        save_preview(os.path.join(prev, "stname.png"), previews["stname"], (20, 100), 4)
        save_preview(os.path.join(prev, "results.png"), previews["results"], (0, 256), 1)
        save_preview(os.path.join(prev, "title.png"), [[r + [0] * 56 for r in previews["title"]]], (0, 152), 1)
        from PIL import Image
        sheet = Image.new("RGB", (640, 720))
        for i, (pal, img) in enumerate(previews["chapters"] + [previews["select"]]):
            im = Image.new("RGB", (320, 240))
            im.putdata([pal[v] for row in img for v in row])
            sheet.paste(im, ((i % 2) * 320, (i // 2) * 240))
        sheet.save(os.path.join(prev, "chapters.png"))
        save_preview(os.path.join(prev, "worldmap.png"), previews["worldmap"], (40, 256), 2)
    print("ok: WPNAME, STNAME, PACK, STARTUP, SPRITE, CARD ->", OUT)


if __name__ == "__main__":
    main()
