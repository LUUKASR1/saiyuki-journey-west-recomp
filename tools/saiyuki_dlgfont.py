"""Fonte do diálogo/menus do Saiyuki (SLUS-01381).

Formato: glifo 8x12 px, 4bpp (nibble baixo = pixel da esquerda), 48 bytes, tinta = 0xF, sombra = 0xA.
Indexado pelo código do caractere: glifo(c) = base + c*0x30. Na RAM, base = 0x80117830 (glifo 'a' = 0x80118A60).

Uso:
  python -I saiyuki_dlgfont.py show <arquivo> <base_hex> <codigos_hex,...>
"""
import sys

CELL = 0x30
MAP = {0: ".", 0xF: "#", 0xA: "s"}


def glyph_rows(data, base, code):
    o = base + code * CELL
    rows = []
    for y in range(12):
        line = ""
        for x in range(8):
            b = data[o + y * 4 + x // 2]
            n = (b & 15) if x % 2 == 0 else (b >> 4)
            line += MAP.get(n, "?")
        rows.append(line)
    return rows


def show(data, base, codes):
    gl = [glyph_rows(data, base, c) for c in codes]
    print("   ".join(f"{c:02X}      " for c in codes))
    for y in range(12):
        print("   ".join(g[y] + "  " for g in gl))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "show":
        d = open(a[1], "rb").read()
        show(d, int(a[2], 16), [int(c, 16) for c in a[3].split(",")])
    else:
        print(__doc__)
