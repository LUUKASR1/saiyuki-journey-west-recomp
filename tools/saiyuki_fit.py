"""Mede falas do roteiro em pixels com a tabela de larguras do jogo e simula a quebra automática de linha.

Uso:
  python -I saiyuki_fit.py <SLUS_013.81 com a fonte PT-BR> <roteiro.txt> [--box PX] [--max-lines N]
Caixa de diálogo: 192 px úteis, 3 linhas (calibrado no jogo). Lista as falas que não cabem.
"""
import re
import sys

WIDTH_BASE = 0xA677C
CHARMAP = {"á": 0x5B, "à": 0x5D, "â": 0x5E, "ã": 0x5F, "é": 0x60, "ê": 0x7B, "í": 0x7C, "ó": 0x7D, "ô": 0x7E,
           "õ": 0x40, "ú": 0x24, "ç": 0x2A, "É": 0x3D, "Á": 0x3B, "Í": 0x22, "Ó": 0x3C, "Ú": 0x3E, "À": 0x26}


def load_widths(slus):
    d = open(slus, "rb").read()
    return [int.from_bytes(d[WIDTH_BASE + c * 4:WIDTH_BASE + c * 4 + 4], "little") for c in range(0x80)]


def text_width(s, W):
    return sum(W[CHARMAP[c]] if c in CHARMAP else W[ord(c)] if ord(c) < 0x80 else 8 for c in s)


def wrap_lines(text, W, box):
    """Quebra por palavra dentro de cada segmento {n}; retorna lista de linhas visuais."""
    out = []
    for seg in text.split("{n}"):
        words = seg.strip(" ").split(" ")
        cur = ""
        for w in words:
            cand = w if not cur else cur + " " + w
            if text_width(cand, W) <= box or not cur:
                cur = cand
            else:
                out.append(cur)
                cur = w
        out.append(cur)
    return out


def parse(path):
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^<(\d+\.\d+)> ?(.*)$", line.rstrip("\n"))
        if m:
            t = re.sub(r"\{[0-9A-F]{2}\}", "", m.group(2))
            yield m.group(1), t


def main():
    a = sys.argv[1:]
    W = load_widths(a[0])
    box = int(a[a.index("--box") + 1]) if "--box" in a else 192
    maxl = int(a[a.index("--max-lines") + 1]) if "--max-lines" in a else 3
    rows = [(tag, t, wrap_lines(t, W, box)) for tag, t in parse(a[1])]
    hist = {}
    for _, _, ls in rows:
        hist[len(ls)] = hist.get(len(ls), 0) + 1
    print(f"caixa={box}px  linhas visuais por fala: {dict(sorted(hist.items()))}")
    bad = [(tag, t, ls) for tag, t, ls in rows if len(ls) > maxl]
    for tag, t, ls in bad:
        print(f"<{tag}> {len(ls)} linhas: " + " | ".join(ls))
    print(f"{len(bad)} falas acima de {maxl} linhas")


if __name__ == "__main__":
    main()
