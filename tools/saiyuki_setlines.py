"""Troca falas de um roteiro por tag.

Uso: python -I saiyuki_setlines.py <roteiro.txt> <trocas.tsv>
trocas.tsv (UTF-8): uma troca por linha, "slot.idx<TAB>texto novo".
"""
import sys

path, tsv = sys.argv[1], sys.argv[2]
fix = {}
for l in open(tsv, encoding="utf-8").read().splitlines():
    if l.strip():
        k, v = l.split("\t", 1)
        fix[k.strip()] = v.strip()
lines = open(path, encoding="utf-8").read().splitlines()
done = set()
for i, l in enumerate(lines):
    k = l[1:8]
    if l.startswith("<") and k in fix:
        lines[i] = "<%s> %s" % (k, fix[k])
        done.add(k)
open(path, "w", encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")
missing = set(fix) - done
print("trocadas %d de %d%s" % (len(done), len(fix), (" | faltando: " + ", ".join(sorted(missing))) if missing else ""))
sys.exit(1 if missing else 0)
