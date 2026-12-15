"""Ícones do Saiyuki Remaster (Windows .ico + janela, Android adaptativo).

Uso:  python -I saiyuki_icon.py <retrato.png> <raiz SaiyukiRecomp>

<retrato.png> é o retrato de batalha do Sanzo em HD (textura 8bpp do pacote
hud_pack/replacements/hud, guardada girada 90° como na VRAM). Gera:
  assets/saiyuki.ico            exe (16..256 px)
  assets/psxrecomp.png          ícone da janela (o runtime copia o PNG ao lado do .ico)
  android/res/mipmap-*/ic_launcher.png, ic_launcher_foreground.png
  android/res/mipmap-*/ic_launcher_background.png, mipmap-anydpi-v26/ic_launcher.xml
Moldura: azul-marinho com borda dourada, as cores do tema do menu.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

NAVY = (14, 21, 52, 255)
NAVY2 = (28, 38, 84, 255)
GOLD = (201, 162, 74, 255)
GOLD_HI = (246, 220, 142, 255)


def portrait(path):
    im = Image.open(path).convert('RGBA').rotate(-90, expand=True)   # retrato em pé
    w = im.width
    return im.crop((0, 0, w, w))                                       # rosto e chapéu


def rounded_mask(size, radius, scale=4):
    m = Image.new('L', (size * scale, size * scale), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size * scale - 1, size * scale - 1), radius * scale, fill=255)
    return m.resize((size, size), Image.LANCZOS)


def framed(art, size, radius_frac=0.22, border_frac=0.045):
    """Retrato dentro de um quadrado arredondado com borda dourada dupla."""
    s = 4 * size
    r = int(s * radius_frac)
    b = max(2, int(s * border_frac))
    base = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((0, 0, s - 1, s - 1), r, fill=GOLD)
    d.rounded_rectangle((b // 3, b // 3, s - 1 - b // 3, s - 1 - b // 3), r, outline=GOLD_HI, width=max(1, b // 4))
    inner = s - 2 * b
    pic = art.resize((inner, inner), Image.LANCZOS)
    m = Image.new('L', (inner, inner), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, inner - 1, inner - 1), max(1, r - b), fill=255)
    base.paste(pic, (b, b), m)
    return base.resize((size, size), Image.LANCZOS)


def ring(art, size):
    """Primeiro plano do ícone adaptativo: retrato redondo com aro dourado, na área segura (66/108)."""
    s = 4 * size
    out = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    dia = int(s * 66 / 108)
    off = (s - dia) // 2
    d = ImageDraw.Draw(out)
    d.ellipse((off, off, off + dia, off + dia), fill=GOLD)
    b = int(dia * 0.05)
    inner = dia - 2 * b
    pic = art.resize((inner, inner), Image.LANCZOS)
    m = Image.new('L', (inner, inner), 0)
    ImageDraw.Draw(m).ellipse((0, 0, inner - 1, inner - 1), fill=255)
    out.paste(pic, (off + b, off + b), m)
    d.ellipse((off + b // 3, off + b // 3, off + dia - b // 3, off + dia - b // 3), outline=GOLD_HI, width=max(1, b // 4))
    return out.resize((size, size), Image.LANCZOS)


def background(size):
    """Fundo do ícone adaptativo: azul-marinho com brilho no centro."""
    bg = Image.new('RGBA', (size, size), NAVY)
    glow = Image.new('L', (size, size), 0)
    ImageDraw.Draw(glow).ellipse((size * 0.15, size * 0.15, size * 0.85, size * 0.85), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(size * 0.12))
    bg.paste(Image.new('RGBA', (size, size), NAVY2), (0, 0), glow)
    return bg


def main(argv):
    if len(argv) != 2:
        sys.exit(__doc__)
    art = portrait(argv[0])
    root = argv[1]
    assets = os.path.join(root, 'assets')
    os.makedirs(assets, exist_ok=True)
    big = framed(art, 256)
    big.save(os.path.join(assets, 'saiyuki.ico'), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    big.save(os.path.join(assets, 'psxrecomp.png'))

    res = os.path.join(root, 'android', 'res')
    for dens, px in (('mdpi', 48), ('hdpi', 72), ('xhdpi', 96), ('xxhdpi', 144), ('xxxhdpi', 192)):
        d = os.path.join(res, 'mipmap-' + dens)
        os.makedirs(d, exist_ok=True)
        framed(art, px).save(os.path.join(d, 'ic_launcher.png'))
        fg = px * 108 // 48                                   # camada adaptativa: 108 dp
        ring(art, fg).save(os.path.join(d, 'ic_launcher_foreground.png'))
        background(fg).save(os.path.join(d, 'ic_launcher_background.png'))
    d = os.path.join(res, 'mipmap-anydpi-v26')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'ic_launcher.xml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n'
                '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
                '    <background android:drawable="@mipmap/ic_launcher_background" />\n'
                '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
                '</adaptive-icon>\n')
    print('ícones gerados em', assets, 'e', res)


if __name__ == '__main__':
    main(sys.argv[1:])
