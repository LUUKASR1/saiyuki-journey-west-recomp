"""Gera FONT.GRP e SLUS_013.81 com acentos PT-BR para Saiyuki: Journey West (SLUS-01381).

Fonte do diálogo: GRP/FONT.GRP, glifo(c) = 0x6A8 + c*0x30, 8x12 px, 4bpp (nibble baixo = esquerda),
tinta 0xF, sombra 0xA (1 px à direita de cada pixel de tinta).
Tabela de larguras: SLUS_013.81, u32 por código, entrada(c) = 0xA677C + c*4, valor = largura + 1.

Códigos ASCII sem uso no jogo passam a ser letras acentuadas (ver CHARMAP abaixo; o mesmo mapa vai em
tools/saiyuki_text.ps1).

Uso: python -I saiyuki_ptbr_font.py <FONT.GRP orig> <SLUS orig> <pasta saída> [--preview]
"""
import os
import sys

GLYPH_BASE = 0x6A8
CELL = 0x30
WIDTH_BASE = 0xA677C

# letra PT-BR -> código ASCII reaproveitado
CHARMAP = {
    "á": 0x5B, "à": 0x5D, "â": 0x5E, "ã": 0x5F, "é": 0x60, "ê": 0x7B, "í": 0x7C, "ó": 0x7D,
    "ô": 0x7E, "õ": 0x40, "ú": 0x24, "ç": 0x2A, "É": 0x3D, "Á": 0x3B, "Í": 0x23, "Ó": 0x3C,
    "Ú": 0x3E, "À": 0x26,
}
# Í não pode ficar no '#' (0x23): o EXE usa '#' em formatos ("Voice #%3W", "#%02W").
CHARMAP["Í"] = 0x22  # '"' só aparece numa fala do EXE que será traduzida (usar ' no lugar)

# acentos (2 linhas, 5 px, centrados sobre colunas 0-4)
ACC = {
    "acute": ["...#.", "..#.."],
    "grave": [".#...", "..#.."],
    "circ": ["..#..", ".#.#."],
    "tilde": [".##.#", "#..#."],
}

# maiúsculas comprimidas em 6 linhas (linhas 2-7) para caber o acento nas linhas 0-1
CAPS6 = {
    "A": ["..##..", ".#..#.", "#....#", "######", "#....#", "#....#"],
    "E": ["######", "#.....", "#####.", "#.....", "#.....", "######"],
    "I": ["#", "#", "#", "#", "#", "#"],
    "O": [".####.", "#....#", "#....#", "#....#", "#....#", ".####."],
    "U": ["#....#", "#....#", "#....#", "#....#", "#....#", ".####."],
}


def read_ink(font, code):
    """Máscara de tinta (12 linhas x 8) do glifo original."""
    o = GLYPH_BASE + code * CELL
    m = []
    for y in range(12):
        row = []
        for x in range(8):
            b = font[o + y * 4 + x // 2]
            n = (b & 15) if x % 2 == 0 else (b >> 4)
            row.append(n == 0xF)
        m.append(row)
    return m


def blank():
    return [[False] * 8 for _ in range(12)]


def stamp(m, rows, y0, x0=0):
    for dy, r in enumerate(rows):
        for dx, c in enumerate(r):
            if c == "#":
                m[y0 + dy][x0 + dx] = True


def encode(m):
    """Máscara -> 48 bytes 4bpp com sombra automática; retorna (bytes, largura_desenho)."""
    out = bytearray(CELL)
    w = 0
    for y in range(12):
        px = [0] * 8
        for x in range(8):
            if m[y][x]:
                px[x] = 0xF
        for x in range(7):
            if m[y][x] and not m[y][x + 1]:
                px[x + 1] = 0xA
        for x in range(8):
            if px[x]:
                w = max(w, x + 1)
        for k in range(4):
            out[y * 4 + k] = px[2 * k] | (px[2 * k + 1] << 4)
    return bytes(out), w


def build_glyphs(font):
    g = {}
    lower = {"a": 0x61, "e": 0x65, "o": 0x6F, "u": 0x75, "c": 0x63, "i": 0x69}
    spec = {"á": ("a", "acute"), "à": ("a", "grave"), "â": ("a", "circ"), "ã": ("a", "tilde"),
            "é": ("e", "acute"), "ê": ("e", "circ"), "ó": ("o", "acute"), "ô": ("o", "circ"),
            "õ": ("o", "tilde"), "ú": ("u", "acute")}
    for ch, (base, acc) in spec.items():
        m = read_ink(font, lower[base])
        stamp(m, ACC[acc], 0)
        g[ch] = m
    # í: haste do i sem o pingo + acento estreito
    m = read_ink(font, lower["i"])
    m[0] = [False] * 8
    stamp(m, ["..#", ".#."], 0)
    g["í"] = m
    # ç: c + cedilha nas linhas 8-9
    m = read_ink(font, lower["c"])
    stamp(m, ["..#..", ".##.."], 8)
    g["ç"] = m
    # maiúsculas acentuadas
    for ch, (base, acc) in {"É": ("E", "acute"), "Á": ("A", "acute"), "À": ("A", "grave"),
                            "Ó": ("O", "acute"), "Ú": ("U", "acute"), "Í": ("I", "acute")}.items():
        m = blank()
        stamp(m, CAPS6[base], 2)
        if base == "I":
            stamp(m, ["..#", ".#."], 0)
        else:
            stamp(m, [" " + r for r in ACC[acc]], 0)
        g[ch] = m
    return g


def render(m):
    rows = []
    for y in range(12):
        rows.append("".join("#" if m[y][x] else "." for x in range(8)))
    return rows


def main():
    font_in, slus_in, outdir = sys.argv[1:4]
    preview = "--preview" in sys.argv
    font = bytearray(open(font_in, "rb").read())
    slus = bytearray(open(slus_in, "rb").read())
    glyphs = build_glyphs(font)
    for ch, m in glyphs.items():
        code = CHARMAP[ch]
        data, w = encode(m)
        o = GLYPH_BASE + code * CELL
        font[o:o + CELL] = data
        slus[WIDTH_BASE + code * 4:WIDTH_BASE + code * 4 + 4] = (w + 1).to_bytes(4, "little")
    if preview:
        items = list(glyphs.items())
        for i in range(0, len(items), 9):
            chunk = items[i:i + 9]
            print("   ".join(f"{ch} {CHARMAP[ch]:02X}    " for ch, _ in chunk))
            rs = [render(m) for _, m in chunk]
            for y in range(12):
                print("   ".join(r[y] + "  " for r in rs))
            print()
    os.makedirs(os.path.join(outdir, "GRP"), exist_ok=True)
    open(os.path.join(outdir, "GRP", "FONT.GRP"), "wb").write(font)
    open(os.path.join(outdir, "SLUS_013.81"), "wb").write(slus)
    print(f"OK: {len(glyphs)} glifos -> {outdir}")


if __name__ == "__main__":
    main()
