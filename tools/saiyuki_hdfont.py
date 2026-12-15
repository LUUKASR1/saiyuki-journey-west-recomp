"""Fontes HD do Saiyuki para o recurso "Texto em HD" do remaster.

- Diálogo/menus (8x12): FONT.GRP, glifo(i) = 0xCA0 + i*48, i = código - 0x20. Classes 1 tinta, 2 sombra.
- Números/maiúsculas do HUD (8x8): FONT.GRP, glifo(i) = 0x90 + i*32, i = 0..31 para 0x20..0x3F e 32..57 para A..Z.
  Nibbles 1 contorno, 2 miolo, 3 sombra -> classes 3, 1, 2.
Cada letra é desenhada com uma fonte vetorial em escala 4, na posição, linha de base e largura da original. O
runtime pinta as classes com a paleta que o jogo estiver usando.

Uso: python -I saiyuki_hdfont.py <FONT.GRP> <saida.h> [--preview arquivo.png] [--font arquivo.ttf]
"""
import argparse
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from saiyuki_ptbr_font import CHARMAP  # noqa: E402

S = 4                    # escala
CW, CH = 8, 12           # célula original
HH = 13                  # altura desenhada (1 linha a mais para descendentes)
BASE = 0xCA0
COUNT = 96               # códigos 0x20..0x7F
BASELINE = 10            # linha de base da fonte original (y da borda de baixo de 'a')
CAP = 8                  # altura das maiúsculas na fonte original
FONT = r'C:/Windows/Fonts/seguisb.ttf'
FONT8 = r'C:/Windows/Fonts/bahnschrift.ttf'
SHADOW = (2, 2)          # deslocamento da sombra em pixels HD

CODE2CHAR = {v: k for k, v in CHARMAP.items()}


def native(font, i):
    o = BASE + i * 48
    return [[{0xF: 1, 0xA: 2}.get((font[o + y * 4 + x // 2] >> (4 * (x & 1))) & 15, 0)
             for x in range(CW)] for y in range(CH)]


def ink_box(m):
    pts = [(x, y) for y in range(CH) for x in range(CW) if m[y][x] == 1]
    if not pts:
        return None
    return min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts) + 1, max(p[1] for p in pts) + 1


def make_font(path, cap_px):
    size = cap_px
    for _ in range(40):
        f = ImageFont.truetype(path, size)
        b = f.getbbox('H')
        h = b[3] - b[1]
        if h == cap_px:
            return f
        size = max(4, size + (1 if h < cap_px else -1))
    return f


def hd_glyph(m, ch, font, ascent_ref):
    """Máscara HD (L, CW*S x HH*S) com a letra ch alinhada à letra original m."""
    out = Image.new('L', (CW * S, HH * S))
    box = ink_box(m)
    if box is None or ch == ' ':
        return out
    x0, y0, x1, y1 = box
    gb = font.getbbox(ch)
    gw, gh = gb[2] - gb[0], gb[3] - gb[1]
    if gw <= 0 or gh <= 0:
        return out
    img = Image.new('L', (gw + 8, gh + 8))
    ImageDraw.Draw(img).text((4 - gb[0], 4 - gb[1]), ch, font=font, fill=255)
    img = img.crop(img.getbbox())
    gw, gh = img.size
    target_w = (x1 - x0) * S
    # largura: no máximo a da letra original (+1 px HD), para não encostar na vizinha;
    # letras bem mais estreitas que a original são alargadas até 25%, para o espaçamento ficar natural
    want = min(target_w + 1, int(gw * 1.25))
    if gw > target_w + 1 or (gw < target_w * 0.9 and want > gw):
        gw = target_w + 1 if gw > target_w + 1 else want
        img = img.resize((gw, gh), Image.LANCZOS)
    # topo: pela linha de base da fonte vetorial (getbbox é relativo ao ascendente)
    top = BASELINE * S - (ascent_ref - gb[1])
    left = x0 * S + max(0, (target_w - gw) // 2)
    out.paste(img, (left, top))
    return out


def classes(mask):
    w, h = mask.size
    ink = mask.point(lambda v: 255 if v >= 110 else 0)
    sh = Image.new('L', (w, h))
    sh.paste(ink, SHADOW)
    a, b = ink.tobytes(), sh.tobytes()
    return bytes(1 if a[i] else (2 if b[i] else 0) for i in range(w * h))


def build(font_bytes, font_path):
    f = make_font(font_path, CAP * S)
    ascent_ref = f.getbbox('H')[3]   # base do 'H' relativa à origem do texto
    out = []
    for i in range(COUNT):
        code = 0x20 + i
        ch = CODE2CHAR.get(code, chr(code))
        m = native(font_bytes, i)
        out.append((m, classes(hd_glyph(m, ch, f, ascent_ref))))
    return out


def native8(font, i):
    o = 0x90 + i * 32
    return [[{1: 3, 2: 1, 3: 2}.get((font[o + y * 4 + x // 2] >> (4 * (x & 1))) & 15, 0)
             for x in range(8)] for y in range(8)]


# Na fonte 8x8 vários códigos de pontuação são símbolos próprios do jogo (estrela, setas, ×, kanji):
# só estes caracteres ganham versão HD; os outros continuam com o desenho original.
ALLOWED8 = set('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ!()+,-./:=?&')


def build8(font_bytes, path):
    """HD da fonte 8x8: miolo vetorial (classe 1), faixa da direita como sombra (2), contorno (3)."""
    f = ImageFont.truetype(path, 40)
    f.set_variation_by_name(b'Bold')
    out = []
    for i in range(58):
        ch = chr(0x20 + i) if i < 32 else chr(ord('A') + i - 32)
        m = native8(font_bytes, i)
        pts = [(x, y) for y in range(8) for x in range(8) if m[y][x] in (1, 2)]
        canvas = Image.new('L', (8 * S, 8 * S))
        if pts and ch in ALLOWED8:
            x0 = min(p[0] for p in pts); x1 = max(p[0] for p in pts) + 1
            y0 = min(p[1] for p in pts); y1 = max(p[1] for p in pts) + 1
            gb = f.getbbox(ch)
            img = Image.new('L', (gb[2] - gb[0] + 8, gb[3] - gb[1] + 8))
            ImageDraw.Draw(img).text((4 - gb[0], 4 - gb[1]), ch, font=f, fill=255)
            img = img.crop(img.getbbox())
            # cabe exatamente na caixa do miolo original (o contorno fica em volta, como no jogo)
            img = img.resize(((x1 - x0) * S, (y1 - y0) * S), Image.LANCZOS)
            canvas.paste(img, (x0 * S, y0 * S))
        fill = canvas.point(lambda v: 255 if v >= 110 else 0)
        left = Image.new('L', fill.size); left.paste(fill, (-S // 2 - 1, 0))
        edge = ImageChops.subtract(fill, left)                      # faixa da direita do traço
        ring = fill.filter(ImageFilter.MaxFilter(2 * (S // 2) + 3))  # contorno de ~1 px nativo
        a, b, c = fill.tobytes(), edge.tobytes(), ring.tobytes()
        cls = bytes(2 if b[k] else 1 if a[k] else 3 if c[k] else 0 for k in range(len(a)))
        out.append((m, cls))
    return out


def pack(cls):
    packed = bytearray(len(cls) // 4)
    for k, v in enumerate(cls):
        packed[k >> 2] |= v << ((k & 3) * 2)
    return packed


def write_header(path, glyphs, glyphs8):
    w, h = CW * S, HH * S
    lines = ['/* Gerado por tools/saiyuki_hdfont.py: fontes HD (classes 2 bits por pixel). */',
             '#pragma once', '#include <stdint.h>',
             f'#define SY_HDFONT_SCALE {S}', f'#define SY_HDFONT_W {w}', f'#define SY_HDFONT_H {h}',
             f'#define SY_HDFONT_COUNT {len(glyphs)}',
             f'static const uint8_t sy_hdfont[SY_HDFONT_COUNT][{w * h // 4}] = {{']
    lines += ['  {' + ','.join(map(str, pack(cls))) + '},' for _, cls in glyphs]
    lines += ['};', f'#define SY_HDFONT8_COUNT {len(glyphs8)}',
              f'static const uint8_t sy_hdfont8[SY_HDFONT8_COUNT][{8 * S * 8 * S // 4}] = {{']
    lines += ['  {' + ','.join(map(str, pack(cls))) + '},' for _, cls in glyphs8]
    lines.append('};')
    ok = [1 if (chr(0x20 + i) if i < 32 else chr(65 + i - 32)) in ALLOWED8 else 0 for i in range(len(glyphs8))]
    lines.append('static const uint8_t sy_hdfont8_ok[SY_HDFONT8_COUNT] = {' + ','.join(map(str, ok)) + '};')
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')


def preview8(path, glyphs8):
    cols = {1: (240, 200, 80), 2: (170, 110, 30), 3: (30, 20, 10)}
    lo = Image.new('RGB', (len(glyphs8) * 9 * S, 8 * S), (40, 70, 120))
    hi = Image.new('RGB', lo.size, (40, 70, 120))
    for i, (m, cls) in enumerate(glyphs8):
        for y in range(8):
            for x in range(8):
                if m[y][x]:
                    lo.paste(cols[m[y][x]], (i * 9 * S + x * S, y * S, i * 9 * S + x * S + S, y * S + S))
        px = hi.load()
        for k, v in enumerate(cls):
            if v:
                px[i * 9 * S + k % (8 * S), k // (8 * S)] = cols[v]
    im = Image.new('RGB', (lo.width, lo.height * 2 + 4)); im.paste(lo, (0, 0)); im.paste(hi, (0, lo.height + 4))
    im.save(path)


def preview(path, glyphs, text):
    ink, shadow, bg = (238, 238, 238), (60, 60, 60), (40, 70, 120)
    rev = {v: k for k, v in CODE2CHAR.items()}
    codes = [rev.get(c, ord(c)) for c in text]
    n = len(codes)
    lo = Image.new('RGB', (n * 6 * S + 8, CH * S), bg)
    hi = Image.new('RGB', (n * 6 * S + 8, HH * S), bg)
    x = 0
    for c in codes:
        m, cls = glyphs[c - 0x20]
        for y in range(CH):
            for xx in range(CW):
                v = m[y][xx]
                if v:
                    lo.paste(ink if v == 1 else shadow, (x + xx * S, y * S, x + xx * S + S, y * S + S))
        px = hi.load()
        for k, v in enumerate(cls):
            if v:
                X, Y = x + k % (CW * S), k // (CW * S)
                if X < hi.width:
                    px[X, Y] = ink if v == 1 else shadow
        box = ink_box(m)
        x += ((box[2] + 1) if box else 4) * S
    im = Image.new('RGB', (lo.width, lo.height + hi.height + 4), (0, 0, 0))
    im.paste(lo, (0, 0)); im.paste(hi, (0, lo.height + 4))
    im.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('font_grp'); ap.add_argument('header')
    ap.add_argument('--preview'); ap.add_argument('--font', default=FONT)
    ap.add_argument('--text', default='Encanto que restaura pouco HP. Ação, ÁREA, você! Sanzo: Olá, Goku?')
    a = ap.parse_args()
    data = open(a.font_grp, 'rb').read()
    glyphs = build(data, a.font)
    glyphs8 = build8(data, FONT8)
    write_header(a.header, glyphs, glyphs8)
    if a.preview:
        preview(a.preview, glyphs, a.text)
        preview8(a.preview.replace('.png', '_8.png'), glyphs8)
    print('ok:', len(glyphs), 'letras ->', a.header)


if __name__ == '__main__':
    main()
