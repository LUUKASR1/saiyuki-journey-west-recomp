"""Compara a largura em pixels das strings PT do EXE com as do inglês.

Uso:
  python -I saiyuki_exewidth.py [--win N] [--box PX]
- Mensagens com janela ({e}ML/{e}MR): quebra automática em --box px (192); avisa se o PT
  passar de 3 linhas ou de mais linhas que o inglês.
- Demais strings (rótulos, descrições, nomes): limite = maior largura do inglês entre as
  N vizinhas (--win, padrão 6) de cada lado; avisa se o PT passar.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from saiyuki_fit import load_widths, text_width, wrap_lines  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EN = os.path.join(ROOT, "script_en", "SLUS_013.81.txt")
PT = os.path.join(ROOT, "script_ptbr", "SLUS_013.81.txt")
SLUS = os.path.join(ROOT, "build_ptbr", "files", "SLUS_013.81")
LINE = re.compile(r"^<([0-9A-F]{5})(?:!\d+)?> ?(.*)$")
# Faixas que dividem a mesma caixa na tela: o limite é a maior largura do inglês na faixa toda.
BLOCKS = [(0xB31D0, 0xB3594),  # objetivos
          (0xB3ABC, 0xB3D50),  # local do save
          (0xB3ED8, 0xB4738),  # descrições das músicas
          (0xB5258, 0xBEE94),  # diários M e F
          (0xBEF58, 0xBF1AC),  # missões (nome longo)
          (0xBF1BC, 0xBF3A0),  # missões (nome curto)
          (0xBF3B0, 0xC3C14),  # descrições de itens/ataques
          (0xC5738, 0xC5A84),  # nomes de lugares
          (0xDB6A8, 0xDBA98)]  # nomes curtos de personagens/unidades
MSG = re.compile(r"^\{e\}M[LR]\d{5}")


def load(path):
    d = {}
    for ln in open(path, encoding="utf-8-sig"):
        m = LINE.match(ln.rstrip("\n"))
        if m:
            d[m.group(1)] = m.group(2)
    return d


def clean(t):
    t = MSG.sub("", t)
    t = re.sub(r"\{e\}C\d", "", t)
    t = re.sub(r"\{x[0-9A-F]{2}\}", "", t)
    return t.replace("{e}", "")


def main():
    a = sys.argv[1:]
    win = int(a[a.index("--win") + 1]) if "--win" in a else 6
    box = int(a[a.index("--box") + 1]) if "--box" in a else 192
    W = load_widths(SLUS)
    en, pt = load(EN), load(PT)
    keys = list(en)
    wid = {k: max(text_width(s, W) for s in clean(en[k]).split("{n}")) for k in keys}
    bad = []
    for i, k in enumerate(keys):
        if k not in pt or pt[k] == en[k]:
            continue
        if MSG.match(en[k]):
            le = len(wrap_lines(clean(en[k]), W, box))
            lp = len(wrap_lines(clean(pt[k]), W, box))
            if lp > max(3, le):
                bad.append((k, f"{lp} linhas (en {le})", pt[k]))
            continue
        o = int(k, 16)
        blk = next(((a, b) for a, b in BLOCKS if a <= o <= b), None)
        if blk:
            near = [wid[q] for q in keys if blk[0] <= int(q, 16) <= blk[1]]
        else:
            near = [wid[keys[j]] for j in range(max(0, i - win), min(len(keys), i + win + 1))
                    if not MSG.match(en[keys[j]])]
        lim = max(near)
        w = max(text_width(s, W) for s in clean(pt[k]).split("{n}"))
        if w > lim:
            bad.append((k, f"{w}px > {lim}px (+{w - lim})", pt[k]))
    for k, why, t in bad:
        print(f"<{k}> {why}: {t}")
    print(f"{len(bad)} strings acima do limite")


if __name__ == "__main__":
    main()
