"""Texto com fonte TrueType do Windows em máscara binária, para rótulos pequenos (botões, menus, mapa)."""
import os
from PIL import Image, ImageDraw, ImageFont

FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def mask(text, fname, size, cap=None, thresh=0.5, bolden=0, aa=False, track=0):
    """Máscara (linhas de 0/1, ou 0..15 com aa) do texto; ajusta 'size' para a altura de maiúscula 'cap'.
    Devolve (m, top, base): m cortada na largura da tinta; top = linhas acima da linha de base."""
    if cap:
        for s in range(5, 60):
            f = font(fname, s)
            b = f.getbbox("H")
            if b[3] - b[1] >= cap:
                size = s
                break
    f = font(fname, size)
    asc, desc = f.getmetrics()
    W = int(f.getlength(text)) + 8 + bolden
    H = asc + desc + 4
    im = Image.new("L", (W, H))
    d = ImageDraw.Draw(im)
    if not aa:
        d.fontmode = "1"
    if track:
        x = 2
        for ch in text:
            d.text((x, 2), ch, font=f, fill=255)
            x += f.getlength(ch) + track
    else:
        d.text((2, 2), text, font=f, fill=255)
    px = im.load()
    m = [[(px[x, y] / 255 >= thresh) if not aa else round(px[x, y] / 17) for x in range(W)] for y in range(H)]
    if bolden:
        for row in m:
            src = row[:]
            for x in range(len(row)):
                if any(src[max(0, x - k)] for k in range(bolden + 1)):
                    row[x] = max(row[x], max(src[max(0, x - k)] for k in range(bolden + 1)))
    cols = [x for x in range(W) if any(m[y][x] for y in range(H))]
    rows = [y for y in range(H) if any(m[y])]
    if not cols:
        return [[0]], 0, 0
    x0, x1, y0, y1 = cols[0], cols[-1] + 1, rows[0], rows[-1] + 1
    base = 2 + asc
    hb = f.getbbox("H")
    capt = 2 + hb[1]
    out = [r[x0:x1] for r in m[y0:y1]]
    return out, base - y0, base - capt


def outline(m, r=1, diag=True):
    """Pixels em volta da máscara (dilatação), com 1 px de margem extra em cada lado."""
    h, w = len(m), len(m[0])
    out = [[0] * (w + 2 * r) for _ in range(h + 2 * r)]
    for y in range(h):
        for x in range(w):
            if m[y][x]:
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if not diag and dx and dy:
                            continue
                        out[y + dy + r][x + dx + r] = 1
    for y in range(h):
        for x in range(w):
            if m[y][x]:
                out[y + r][x + r] = 0
    return out


def shear(m, step=4):
    """Itálico em pixel: desloca as linhas de cima 1 px para a direita a cada 'step' linhas."""
    h = len(m)
    extra = (h - 1) // step
    out = []
    for r, row in enumerate(m):
        s = (h - 1 - r) // step
        out.append([0] * s + row + [0] * (extra - s))
    return out