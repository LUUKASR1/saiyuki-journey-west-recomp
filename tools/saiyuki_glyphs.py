"""Fonte desenhada do jogo: recorta glifos de imagens 4bpp com texto conhecido e monta texto novo.

Intensidade 0..15 (o índice 4bpp do jogo). Glifos guardados relativos à linha de base.
"""
from PIL import Image, ImageDraw

LOWER_X = "acemnorsuvwxz"   # letras de altura x (para achar linha de base e altura x)


def components(img, x0, y0, x1, y1):
    """Componentes 8-conexos de pixels > 0 dentro do retângulo [x0,x1)x[y0,y1)."""
    seen = set()
    comps = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            if img[y][x] and (x, y) not in seen:
                stack = [(x, y)]
                seen.add((x, y))
                pts = []
                while stack:
                    cx, cy = stack.pop()
                    pts.append((cx, cy))
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            nx, ny = cx + dx, cy + dy
                            if x0 <= nx < x1 and y0 <= ny < y1 and img[ny][nx] and (nx, ny) not in seen:
                                seen.add((nx, ny))
                                stack.append((nx, ny))
                comps.append(pts)
    return comps


def _dist(a, b):
    """Distância mínima (Chebyshev) entre dois conjuntos de pixels."""
    best = 99
    bs = b["pts"]
    for (ax, ay) in a["pts"]:
        for (bx, by) in bs:
            d = max(abs(ax - bx), abs(ay - by))
            if d < best:
                best = d
                if best <= 1:
                    return best
    return best


def segment(img, x0, y0, x1, y1, expected=None, small=12):
    """Glifos ordenados por x. Com 'expected' (nº de letras sem espaços), junta repetidamente o par
    mais próximo (pingos/pedaços pequenos primeiro, depois sobreposição em x) até dar a conta."""
    comps = [{"pts": c, "x0": min(p[0] for p in c), "x1": max(p[0] for p in c) + 1}
             for c in components(img, x0, y0, x1, y1)]

    def merge(a, b):
        a["pts"].extend(b["pts"])
        a["x0"], a["x1"] = min(a["x0"], b["x0"]), max(a["x1"], b["x1"])
        comps.remove(b)

    if expected is None:
        # heurística: pedaços pequenos vão para o vizinho mais próximo; sobreposição em x >= 80%
        changed = True
        while changed:
            changed = False
            comps.sort(key=lambda c: c["x0"])
            for a in comps:
                for b in comps:
                    if a is b:
                        continue
                    ov = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
                    if len(b["pts"]) <= small and _dist(a, b) <= 3 and len(a["pts"]) > len(b["pts"]):
                        merge(a, b); changed = True; break
                    if ov >= 0.8 * min(a["x1"] - a["x0"], b["x1"] - b["x0"]) and len(a["pts"]) >= len(b["pts"]):
                        merge(a, b); changed = True; break
                if changed:
                    break
    else:
        while len(comps) > expected:
            best = None
            for i, a in enumerate(comps):
                for b in comps[i + 1:]:
                    if min(a["x1"], b["x1"]) - max(a["x0"], b["x0"]) < -6:
                        continue
                    sm = min(len(a["pts"]), len(b["pts"]))
                    ov = (min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])) / max(1, min(a["x1"] - a["x0"], b["x1"] - b["x0"]))
                    cost = _dist(a, b) - (3 if sm <= small else 0) - 2 * max(0.0, ov)
                    if best is None or cost < best[0]:
                        best = (cost, a, b)
            if best is None:
                break
            merge(best[1], best[2])
    out = []
    for b in sorted(comps, key=lambda b: b["x0"]):
        c = b["pts"]
        xs = [p[0] for p in c]
        ys = [p[1] for p in c]
        gx0, gx1, gy0, gy1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
        bmp = [[0] * (gx1 - gx0) for _ in range(gy1 - gy0)]
        for (px, py) in c:
            bmp[py - gy0][px - gx0] = img[py][px]
        out.append({"x0": gx0, "x1": gx1, "y0": gy0, "y1": gy1, "bmp": bmp})
    return out


def _median(v, default):
    v = sorted(v)
    return v[len(v) // 2] if v else default


class Atlas:
    """Glifos de um tamanho da fonte. g[c] = {"bmp", "dy" (topo - linha de base), "w", "adv"}."""

    def __init__(self, name=""):
        self.name = name
        self.samples = {}
        self.advs = {}
        self.space_advs = []
        self.lines = []
        self.g = {}
        self.baseline_off = None
        self.xheight = None

    def add_line(self, text, segs):
        chars = [c for c in text if c != " "]
        if len(chars) != len(segs):
            return False
        self.lines.append((text, segs))
        return True

    def finish(self):
        # linha de base: fundo das letras de altura x, por linha
        bl_all, xh_all = [], []
        for text, segs in self.lines:
            chars = [c for c in text if c != " "]
            bls = [s["y1"] for c, s in zip(chars, segs) if c in LOWER_X]
            if not bls:
                bls = [s["y1"] for c, s in zip(chars, segs) if c.isupper() and c not in "JQ"]
            bl = _median(bls, segs[0]["y1"])
            xh = [bl - s["y0"] for c, s in zip(chars, segs) if c in LOWER_X]
            xh_all += xh
            i, prev, sp = 0, None, False
            for c in text:
                if c == " ":
                    sp = True
                    continue
                s = segs[i]
                self.samples.setdefault(c, []).append({"bmp": s["bmp"], "dy": s["y0"] - bl, "w": s["x1"] - s["x0"]})
                if prev is not None:
                    pc, ps = prev
                    d = s["x0"] - ps["x0"]
                    if sp:
                        self.space_advs.append((pc, d))
                    else:
                        self.advs.setdefault(pc, []).append(d)
                prev, sp = (c, s), False
                i += 1
        self.xheight = _median(xh_all, 8)
        gaps = [a - self.samples[c][0]["w"] for c, v in self.advs.items() for a in v]
        self.gap = _median(gaps, 1)
        for c, v in self.samples.items():
            s = v[0]
            adv = _median(self.advs.get(c, []), s["w"] + self.gap)
            self.g[c] = {"bmp": s["bmp"], "dy": s["dy"], "w": s["w"], "adv": adv}
        sp = [d - self.g[c]["adv"] for c, d in self.space_advs]
        self.space = _median(sp, self.xheight)
        return self

    # ---------- glifos derivados ----------
    def has(self, c):
        return c in self.g

    def scaled_from(self, other, c, factor, newc=None):
        """Copia o glifo c de outro tamanho, redimensionado."""
        src = other.g[c]
        h, w = len(src["bmp"]), src["w"]
        im = Image.new("L", (w, h))
        im.putdata([v * 17 for row in src["bmp"] for v in row])
        nw, nh = max(1, round(w * factor)), max(1, round(h * factor))
        im = im.resize((nw, nh), Image.LANCZOS)
        px = list(im.getdata())
        bmp = [[min(15, max(0, round(px[y * nw + x] / 17))) for x in range(nw)] for y in range(nh)]
        self.g[newc or c] = {"bmp": bmp, "dy": round(src["dy"] * factor), "w": nw,
                             "adv": round(src["adv"] * factor)}

    def _paste(self, g, mark, mx, my):
        """Junta 'mark' (lista de linhas) ao glifo g em (mx,my) relativos ao canto do glifo."""
        bmp, dy, w = [r[:] for r in g["bmp"]], g["dy"], g["w"]
        mh, mw = len(mark), len(mark[0])
        top = min(0, my)
        left = min(0, mx)
        H = max(len(bmp), my + mh) - top
        W = max(w, mx + mw) - left
        out = [[0] * W for _ in range(H)]
        for y, row in enumerate(bmp):
            for x, v in enumerate(row):
                out[y - top][x - left] = v
        for y, row in enumerate(mark):
            for x, v in enumerate(row):
                yy, xx = my + y - top, mx + x - left
                out[yy][xx] = max(out[yy][xx], v)
        return {"bmp": out, "dy": dy + top, "w": W, "adv": g["adv"] - left}

    def _mark(self, kind, size):
        """Desenha acento em supersample 4x; size = altura x da fonte."""
        S = 4
        w = max(4, round(size * 0.45))
        h = max(3, round(size * 0.3))
        stroke = max(1.0, size / 9.0)
        im = Image.new("L", (w * S, h * S))
        d = ImageDraw.Draw(im)
        lw = max(1, round(stroke * S))
        if kind == "acute":
            d.line([(w * S * 0.25, h * S - lw), (w * S * 0.85, lw * 0.5)], fill=255, width=lw)
        elif kind == "grave":
            d.line([(w * S * 0.15, lw * 0.5), (w * S * 0.75, h * S - lw)], fill=255, width=lw)
        elif kind == "circ":
            d.line([(lw * 0.5, h * S - lw), (w * S / 2, lw * 0.5), (w * S - lw * 0.5, h * S - lw)], fill=255, width=lw, joint="curve")
        elif kind == "tilde":
            pts = []
            for i in range(17):
                t = i / 16
                import math
                pts.append((lw * 0.5 + t * (w * S - lw), h * S / 2 - math.sin(t * 2 * math.pi) * (h * S / 2 - lw)))
            d.line(pts, fill=255, width=lw, joint="curve")
        elif kind == "cedil":
            w2, h2 = max(3, round(size * 0.3)), max(3, round(size * 0.35))
            im = Image.new("L", (w2 * S, h2 * S))
            d = ImageDraw.Draw(im)
            d.line([(w2 * S * 0.45, 0), (w2 * S * 0.45, h2 * S * 0.35), (w2 * S - lw, h2 * S * 0.6),
                    (w2 * S * 0.5, h2 * S - lw), (lw * 0.5, h2 * S - lw)], fill=255, width=lw, joint="curve")
            w, h = w2, h2
        im = im.resize((w, h), Image.BOX)
        px = list(im.getdata())
        return [[min(15, round(px[y * w + x] / 255 * 15 * 1.15)) for x in range(w)] for y in range(h)]

    def accented(self, base, kind, newc):
        g = self.g[base]
        if base == "i":   # tira o pingo: tudo acima da altura x
            cut = -self.xheight - 1 - g["dy"]
            g = dict(g, bmp=[[0] * g["w"] if y < cut else row[:] for y, row in enumerate(g["bmp"])])
        mark = self._mark(kind, self.xheight)
        mh, mw = len(mark), len(mark[0])
        bmp = g["bmp"]
        if kind == "cedil":
            # embaixo, no centro da base da letra
            bottom = len(bmp) - 1
            cols = [x for x in range(g["w"]) if bmp[bottom][x]] or [g["w"] // 2]
            cx = sum(cols) / len(cols)
            self.g[newc] = self._paste(g, mark, round(cx - mw / 2 + 0.5), len(bmp) - 1)
            return
        rows = [y for y in range(len(bmp)) if any(bmp[y])]
        top = rows[0] if rows else 0
        band = [x for y in range(top, min(top + 3, len(bmp))) for x in range(g["w"]) if bmp[y][x]]
        cx = sum(band) / len(band) if band else g["w"] / 2
        gap = max(1, round(self.xheight / 8))
        self.g[newc] = self._paste(g, mark, round(cx - mw / 2), top - gap - mh)

    def stroke(self):
        """Espessura típica do traço (corridas horizontais com intensidade >= 8 em l/i/I)."""
        runs = []
        for c in "liIt":
            if c not in self.g:
                continue
            for row in self.g[c]["bmp"]:
                n = 0
                for v in row + [0]:
                    if v >= 8:
                        n += 1
                    elif n:
                        runs.append(n)
                        n = 0
        return _median(runs, max(1, round(self.xheight / 8)))

    def synth(self, c):
        """Desenha glifos que não existem nas imagens: '-', 'z', 'J', 'x', 'q'."""
        import math
        xh = self.xheight
        sw = self.stroke()
        S = 4
        slant = 0.18
        if c == "J" and "I" in self.g:
            g = self.g["I"]
            h = len(g["bmp"])
            desc = max(2, round(xh * 0.3))
            im = Image.new("L", (g["w"], h))
            im.putdata([v * 17 for row in g["bmp"] for v in row])
            im = im.resize((g["w"], h + desc), Image.LANCZOS)
            px = list(im.getdata())
            bmp = [[min(15, round(px[y * g["w"] + x] / 17)) for x in range(g["w"])] for y in range(h + desc)]
            self.g["J"] = {"bmp": bmp, "dy": g["dy"], "w": g["w"], "adv": g["adv"]}
            return True
        if c == "-":
            w, h = max(3, round(xh * 0.5)), max(1, round(sw))
            bmp = [[15] * w for _ in range(h)]
            self.g["-"] = {"bmp": bmp, "dy": -round(xh * 0.5) - h // 2, "w": w, "adv": w + self.gap}
            return True
        if c in "zx":
            w = round(xh * 0.8)
            h = xh
            W = w + round(h * slant) + 2
            im = Image.new("L", (W * S, (h + 2) * S))
            d = ImageDraw.Draw(im)
            lw = max(S, round(sw * S))

            def P(x, y):  # y=0 topo da altura x
                return ((x + (h - y) * slant + 1) * S, (y + 1) * S)
            if c == "z":
                d.line([P(0.1 * w, 0.5), P(w * 0.95, 0.5), P(w * 0.05, h - 0.5), P(w * 0.95, h - 0.5)], fill=255, width=lw, joint="curve")
            else:
                d.line([P(0.05 * w, 0.5), P(w * 0.95, h - 0.5)], fill=255, width=lw)
                d.line([P(0.95 * w, 0.5), P(w * 0.05, h - 0.5)], fill=255, width=lw)
            im = im.resize((W, h + 2), Image.BOX)
            px = list(im.getdata())
            bmp = [[min(15, round(px[y * W + x] / 255 * 15 * 1.1)) for x in range(W)] for y in range(h + 2)]
            self.g[c] = {"bmp": bmp, "dy": -h - 1, "w": W, "adv": W + self.gap}
            return True
        return False

    def ensure(self, text, fallbacks=()):
        """Cria acentuados que faltam; tenta fallbacks [(atlas, fator)] para letras ausentes."""
        acc = {"á": ("a", "acute"), "à": ("a", "grave"), "â": ("a", "circ"), "ã": ("a", "tilde"),
               "é": ("e", "acute"), "ê": ("e", "circ"), "í": ("i", "acute"), "ó": ("o", "acute"),
               "ô": ("o", "circ"), "õ": ("o", "tilde"), "ú": ("u", "acute"), "ç": ("c", "cedil"),
               "Á": ("A", "acute"), "É": ("E", "acute"), "Í": ("I", "acute"), "Ó": ("O", "acute"),
               "Ú": ("U", "acute"), "Â": ("A", "circ"), "Ê": ("E", "circ"), "Ô": ("O", "circ"),
               "Ã": ("A", "tilde"), "Õ": ("O", "tilde"), "Ç": ("C", "cedil")}
        missing = []
        for c in text:
            if c == " " or c in self.g:
                continue
            base = acc.get(c, (c, None))[0]
            if base not in self.g:
                for other, f in fallbacks:
                    if base in other.g:
                        self.scaled_from(other, base, f)
                        break
            if base not in self.g:
                self.synth(base)
            if base not in self.g:
                missing.append(c)
                continue
            if c in acc:
                self.accented(base, acc[c][1], c)
        return missing

    # ---------- desenho ----------
    def layout(self, text, space=None, track=0):
        space = self.space if space is None else space
        x = 0
        pos = []
        for i, c in enumerate(text):
            if c == " ":
                x += space
                continue
            pos.append((c, x))
            x += self.g[c]["adv"] + track
        if not pos:
            return [], 0, 0
        x0 = min(p for _, p in pos)
        x1 = max(p + self.g[c]["w"] for c, p in pos)
        return pos, x0, x1

    def width(self, text, **kw):
        _, a, b = self.layout(text, **kw)
        return b - a

    def draw(self, canvas, text, cx, baseline, intensity=None, **kw):
        """Centraliza em cx; baseline = linha de base absoluta. intensity(x,y,v) -> v opcional."""
        pos, a, b = self.layout(text, **kw)
        left = round(cx - (b - a) / 2) - a
        for c, p in pos:
            g = self.g[c]
            for r, row in enumerate(g["bmp"]):
                for q, v in enumerate(row):
                    if v:
                        yy, xx = baseline + g["dy"] + r, left + p + q
                        if 0 <= yy < len(canvas) and 0 <= xx < len(canvas[0]):
                            if intensity:
                                v = intensity(xx, yy, v)
                            canvas[yy][xx] = max(canvas[yy][xx], v)
        return left + a, left + b
