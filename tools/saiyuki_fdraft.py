"""Gera o roteiro da versão F (Sanzo mulher) reaproveitando a tradução da versão M.

Uso: python -I saiyuki_fdraft.py <XX> [<XX>...]      (ex.: AB MS BB MB EB)

Para cada fala de script_en/XXEVENTF.txt:
  - inglês igual ao da mesma tag na versão M  -> copia a tradução M;
  - inglês igual a outra fala da versão M      -> copia a tradução daquela fala;
  - inglês diferente                           -> deixa "@@ <inglês F>" (precisa traduzir).
Grava script_ptbr/XXEVENTF.txt (não sobrescreve se já existir, a menos que use --force)
e script_ptbr/_parts/XXEVENTF_novas.txt com "tag<TAB>inglês M da mesma tag<TAB>inglês F".
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = re.compile(r"^<(\d{3}\.\d{3})> ?(.*)$")


def load(p):
    d = {}
    for l in open(p, encoding="utf-8").read().splitlines():
        m = TAG.match(l)
        if m:
            d[m.group(1)] = m.group(2)
    return d


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"\s*\{n\}\s*", "{n}", s)).strip()


def main():
    force = "--force" in sys.argv
    for xx in [a.upper() for a in sys.argv[1:] if not a.startswith("--")]:
        en_m = load(os.path.join(ROOT, "script_en", xx + "EVENTM.txt"))
        pt_m = load(os.path.join(ROOT, "script_ptbr", xx + "EVENTM.txt"))
        by_text = {}
        for k, v in en_m.items():
            by_text.setdefault(norm(v), k)
        src = open(os.path.join(ROOT, "script_en", xx + "EVENTF.txt"), encoding="utf-8").read().splitlines()
        out, novas, same, moved = [], [], 0, 0
        for l in src:
            m = TAG.match(l)
            if not m:
                out.append(l)
                continue
            k, e = m.group(1), norm(m.group(2))
            if norm(en_m.get(k, "\0")) == e:
                out.append("<%s> %s" % (k, pt_m[k])); same += 1
            elif e in by_text:
                out.append("<%s> %s" % (k, pt_m[by_text[e]])); moved += 1
            else:
                out.append("<%s> @@ %s" % (k, e))
                novas.append("%s\t%s\t%s" % (k, norm(en_m.get(k, "")), e))
        dst = os.path.join(ROOT, "script_ptbr", xx + "EVENTF.txt")
        if os.path.exists(dst) and not force:
            print(xx, "já existe, pulei (use --force)")
            continue
        open(dst, "w", encoding="utf-8", newline="").write("\r\n".join(out) + "\r\n")
        open(os.path.join(ROOT, "script_ptbr", "_parts", xx + "EVENTF_novas.txt"), "w", encoding="utf-8").write("\n".join(novas) + "\n")
        print("%sEVENTF: copiadas=%d (outra tag=%d) novas=%d" % (xx, same + moved, moved, len(novas)))


if __name__ == "__main__":
    main()
