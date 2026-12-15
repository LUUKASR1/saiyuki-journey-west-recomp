"""Nomes que NÃO se traduzem: armas, armaduras, acessórios, itens, magias, golpes e técnicas.

Lê esses nomes das tabelas do EXE e lista as falas em que o inglês cita um deles e a
tradução não o mantém escrito igual.

Uso: python -I saiyuki_names.py <SLUS original> <NOME> [<NOME>...]   (ex.: ABEVENTM MSEVENTM)
     --dump <saida.txt>   grava a lista de nomes
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = re.compile(r"^<(\d{3}\.\d{3})> ?(.*)$")
# offsets no SLUS_013.81: (armas, armaduras, acessórios, itens) e (técnicas, magias, golpes)
RANGES = [(0xC3C3C, 0xC4E20), (0xC5100, 0xC5738)]


def names(path):
    data = open(path, "rb").read()
    out = set()
    for a, b in RANGES:
        for m in re.finditer(rb"[\x20-\x7E]{3,}", data[a:b]):
            s = m.group().decode("ascii").strip()
            s = re.sub(r"^(a|an|the) ", "", s)
            if len(s) >= 4 and s[0].isalpha():
                out.add(s)
    return out


def load(path):
    d = {}
    for l in open(path, encoding="utf-8").read().splitlines():
        m = TAG.match(l)
        if m:
            d[m.group(1)] = m.group(2)
    return d


def main():
    args = sys.argv[1:]
    dump = None
    if "--dump" in args:
        i = args.index("--dump"); dump = args[i + 1]; del args[i:i + 2]
    slus, files = args[0], args[1:]
    ns = sorted(names(slus), key=len, reverse=True)
    if dump:
        open(dump, "w", encoding="utf-8").write("\n".join(sorted(ns, key=str.lower)) + "\n")
    pats = [(n, re.compile(r"(?<![A-Za-z])" + re.escape(n) + r"(?![A-Za-z])", re.I)) for n in ns]
    total = 0
    for f in files:
        en = load(os.path.join(ROOT, "script_en", f + ".txt"))
        pt = load(os.path.join(ROOT, "script_ptbr", f + ".txt"))
        for k, e in en.items():
            rest, miss = e, []
            for n, p in pats:
                m = p.search(rest)
                if m:
                    word = m.group()
                    if word not in pt.get(k, ""):
                        miss.append(word)
                    rest = rest[:m.start()] + " " + rest[m.end():]
            if miss:
                total += 1
                print("%s %s | %s | EN: %s | PT: %s" % (f, k, ", ".join(miss), e, pt.get(k, "")))
    print("nomes=%d | falas com nome alterado: %d" % (len(ns), total))


if __name__ == "__main__":
    main()
