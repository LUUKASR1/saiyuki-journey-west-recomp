"""HUD em HD para o Saiyuki (pacote de texturas do PSXRecomp, formato DuckStation).

Uso:  python -I saiyuki_hudhd.py <pasta-do-pacote> [--scale 4] [--preview <png>]

Lê <pacote>/dumps (texturas capturadas com DumpTexturePages: true) e escreve em
<pacote>/replacements/hud as versões em alta resolução de:
  - tudo que vem do atlas do HUD de batalha (SPRITE.GRP: molduras, siglas,
    ícones, dígitos, barras), reconhecido pelos pixels;
  - os retratos de batalha (texturas 8bpp).
O nome de cada arquivo é o mesmo do dump (a identidade é o hash da página),
então o pacote só cobre o que já foi capturado: capture mais telas e rode de novo.

Ampliação do atlas: em vez de pixels grandes, cada índice de cor vira uma máscara
ampliada com suavização e cada pixel novo fica com o índice de máscara mais forte.
As bordas em escada viram curvas, as cores continuam exatamente as da paleta
(transparência e STP preservadas) e linhas de 1 px continuam inteiras.
"""
import os
import re
import sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

GRP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build_ptbr', 'files', 'GRP', 'SPRITE.GRP')
W, H, PITCH = 424, 272, 212
# O atlas fica na VRAM em (854,0) (palavras): página 13 a partir do texel 88, página 14 inteira.
PAGES = ((13, -88), (14, 168))
FONT = r'C:/Windows/Fonts/bahnschrift.ttf'
# Siglas redesenhadas com fonte vetorial (caixa no atlas, texto, estilo).
#   emb: letras com miolo (índice 14), contorno à esquerda/acima e sombra à direita/abaixo
#   brk: letras escuras (2) com sombra (3) sobre o fundo (7) de uma etiqueta com colchetes
LABELS = [
    *[(x0, 19, x1, 30, t, 'emb') for x0, x1, t in (
        (168, 192, 'LUTA'), (194, 215, 'MAG'), (219, 238, 'VEL'), (242, 262, 'SOR'), (267, 286, 'ATQ'),
        (290, 309, 'DEF'), (314, 335, 'ATM'), (337, 359, 'DFM'), (361, 383, 'MOV'), (386, 408, 'ARM'))],
    *[(x0, y0, x1, 46, t, 'emb') for x0, y0, x1, t in (
        (171, 35, 190, 'ALC'), (192, 32, 216, 'ÁREA'), (219, 35, 238, 'EFT'), (243, 35, 262, 'ESP'),
        (267, 35, 286, 'CUR'), (290, 35, 309, 'ABS'), (315, 35, 334, 'PRE'), (336, 35, 360, 'COND'))],
    (344, 128, 364, 136, 'LV', 'brk'), (376, 128, 408, 136, 'EXP', 'brk'),
    (350, 136, 374, 144, 'HP', 'brk'), (382, 136, 406, 144, 'MP', 'brk'),
    (136, 128, 156, 136, 'LV', 'brk'), (136, 140, 164, 148, 'EXP', 'brk'),
    (136, 152, 158, 160, 'HP', 'brk'), (136, 164, 158, 172, 'MP', 'brk'),
]
NAME = re.compile(r'texpage-(P4|STP4|P8|STP8)-([0-9A-Fa-f]{16})-([0-9A-Fa-f]{16})-(\d+)x(\d+)-(\d+)-(\d+)-(\d+)x(\d+)-P(\d+)-(\d+)\.png$')


def load_atlas():
    d = open(GRP, 'rb').read()
    return [[(d[y * PITCH + x // 2] >> 4) if x & 1 else (d[y * PITCH + x // 2] & 15) for x in range(W)] for y in range(H)]


def smooth_indices(idx, w, h, s):
    """Mapa de índices w x h -> (w*s) x (h*s) com contornos suavizados."""
    labels = sorted({v for row in idx for v in row})
    flat = [v for row in idx for v in row]
    best = None
    out = None
    for lab in labels:
        m = Image.new('L', (w, h))
        m.putdata([255 if v == lab else 0 for v in flat])
        big = m.resize((w * s, h * s), Image.BICUBIC).filter(ImageFilter.GaussianBlur(s * 0.18))
        data = list(big.getdata())
        if best is None:
            best = data
            out = [lab] * len(data)
            continue
        for i, v in enumerate(data):
            if v > best[i]:
                best[i] = v
                out[i] = lab
    return out


def text_mask(text, w, h, variation=b'Bold Condensed'):
    """Máscara L do texto ajustada exatamente a w x h pixels."""
    f = ImageFont.truetype(FONT, 200)
    f.set_variation_by_name(variation)
    x0, y0, x1, y1 = f.getbbox(text)
    m = Image.new('L', (x1 - x0 + 8, y1 - y0 + 8))
    ImageDraw.Draw(m).text((4 - x0, 4 - y0), text, font=f, fill=255)
    m = m.crop(m.getbbox())
    return m.resize((max(1, w), max(1, h)), Image.LANCZOS)


def paint(hd, wd, x, y, mask, lab, thr=128):
    mw, mh = mask.size
    data = mask.tobytes()
    for j in range(mh):
        row = (y + j) * wd + x
        for i in range(mw):
            if data[j * mw + i] >= thr:
                hd[row + i] = lab


def redraw_labels(hd, idx, s):
    """Troca as letras de pixel das siglas por texto vetorial no mapa de índices HD."""
    wd = W * s
    for x0, y0, x1, y1, text, style in LABELS:
        cells = [idx[y][x] for y in range(y0, y1) for x in range(x0, x1)]
        if style == 'emb':
            if 14 not in cells:
                continue
            # contorno: o índice à esquerda do primeiro miolo; sombra: o outro
            outline = shade = None
            for y in range(y0, y1):
                for x in range(x0 + 1, x1):
                    if idx[y][x] == 14 and idx[y][x - 1] not in (0, 14) and outline is None:
                        outline = idx[y][x - 1]
            others = sorted({v for v in cells if v not in (0, 14, outline)}, key=cells.count, reverse=True)
            shade = others[0] if others else outline
            for y in range(y0 * s, y1 * s):
                for x in range(x0 * s, x1 * s):
                    hd[y * wd + x] = 0
            bw, bh = (x1 - x0) * s, (y1 - y0) * s
            # contorno de 1 px nativo em volta (como o original) e sombra meio px abaixo/à direita
            m = text_mask(text, bw - 2 * s - s // 2, bh - 2 * s - s // 2)
            fill = Image.new('L', (bw, bh))
            fill.paste(m, (s, s))
            ring = fill.filter(ImageFilter.MaxFilter(2 * s + 1))
            sh = Image.new('L', (bw, bh))
            sh.paste(ring.crop((0, 0, bw - s // 2, bh - s // 2)), (s // 2, s // 2))
            paint(hd, wd, x0 * s, y0 * s, sh, shade)
            paint(hd, wd, x0 * s, y0 * s, ring, outline)
            paint(hd, wd, x0 * s, y0 * s, fill, 14)
        else:
            pts = [(x, y) for y in range(y0, y1) for x in range(x0, x1) if idx[y][x] in (2, 3)]
            if not pts:
                continue
            lx0 = min(p[0] for p in pts); lx1 = max(p[0] for p in pts) + 1
            ly0 = min(p[1] for p in pts); ly1 = max(p[1] for p in pts) + 1
            for y in range(ly0 * s, ly1 * s):
                for x in range(lx0 * s, lx1 * s):
                    hd[y * wd + x] = 7
            bw, bh = (lx1 - lx0) * s, (ly1 - ly0) * s
            m = text_mask(text, bw - s // 2, bh - s // 2, b'Bold SemiCondensed')
            sh = Image.new('L', (bw, bh)); sh.paste(m, (s // 2, s // 2))
            paint(hd, wd, lx0 * s, ly0 * s, sh, 3)
            paint(hd, wd, lx0 * s, ly0 * s, m, 2)


def atlas_match(idx, im, ox, oy, w, h):
    """Posição do dump no atlas e o mapa índice->RGBA, ou None."""
    px = im.load()
    for _page, dx in PAGES:
        ax = ox + dx
        if ax < 0 or ax + w > W or oy + h > 256:
            continue
        mp = {}
        ok = True
        for y in range(h):
            row = idx[oy + y]
            for x in range(w):
                c = px[x, y]
                if mp.setdefault(row[ax + x], c) != c:
                    ok = False
                    break
            if not ok:
                break
        if ok and len(mp) > 1:
            return ax, oy, mp
    return None


def upscale_painted(im, s):
    """Retrato (8bpp, pintado): Lanczos + nitidez; alfa recortado sem meio-termo."""
    rgb = im.convert('RGB').resize((im.width * s, im.height * s), Image.LANCZOS)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=s * 0.6, percent=70, threshold=2))
    a = im.getchannel('A').resize(rgb.size, Image.NEAREST)
    out = rgb.convert('RGBA')
    out.putalpha(a)
    return out


def main(argv):
    root = argv[0]
    s = int(argv[argv.index('--scale') + 1]) if '--scale' in argv else 4
    dumps = os.path.join(root, 'dumps')
    out_dir = os.path.join(root, 'replacements', 'hud')
    os.makedirs(out_dir, exist_ok=True)
    idx = load_atlas()
    hd = None
    n_atlas = n_port = 0
    for fn in sorted(os.listdir(dumps)):
        m = NAME.match(fn)
        if not m:
            continue
        mode = m.group(1)
        ox, oy, w, h = map(int, m.group(6, 7, 8, 9))
        im = Image.open(os.path.join(dumps, fn)).convert('RGBA')
        dst = os.path.join(out_dir, fn)
        if mode in ('P4', 'STP4'):
            hit = atlas_match(idx, im, ox, oy, w, h)
            if not hit:
                continue
            if hd is None:
                hd = smooth_indices(idx, W, H, s)
                redraw_labels(hd, idx, s)
            ax, ay, mp = hit
            fill = next(iter(mp.values()))
            out = Image.new('RGBA', (w * s, h * s))
            data = []
            for y in range(ay * s, (ay + h) * s):
                base = y * W * s
                for x in range(ax * s, (ax + w) * s):
                    data.append(mp.get(hd[base + x], (0, 0, 0, 0) if fill is None else (0, 0, 0, 0)))
            out.putdata(data)
            out.save(dst)
            n_atlas += 1
        elif mode == 'P8' and w >= 32 and h >= 32:
            upscale_painted(im, s).save(dst)
            n_port += 1
    print(f'ok: {n_atlas} do atlas do HUD, {n_port} retratos -> {out_dir}')
    if '--preview' in argv and hd is not None:
        prev = Image.new('L', (W * s, H * s))
        prev.putdata([v * 17 for v in hd])
        prev.save(argv[argv.index('--preview') + 1])


if __name__ == '__main__':
    main(sys.argv[1:])
