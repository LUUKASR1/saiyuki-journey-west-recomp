"""Monta script_ptbr/<NOME>.txt a partir de script_ptbr/_parts/<NOME>_NN.txt e confere tudo.

Uso: python -I saiyuki_assemble.py <NOME>          (ex.: BBEVENTM)
     python -I saiyuki_assemble.py <NOME> --check  (só confere o arquivo já montado)

Confere: mesmas tags/cabeçalhos do script_en na mesma ordem; caracteres que o jogo
não tem ou que colidem com o mapa de acentos (" & [ ] ^ _ ` { | } ~ @ $ * = ; < >);
letras fora do mapa. Depois rode saiyuki_fit.py para a caixa de 3 linhas.
"""
import glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACCENTS = set("áàâãéêíóôõúçÉÁÍÓÚÀ")
STRIP_OK = set("ÂÊÔÃÕÇ")  # sem glifo: o encoder tira o acento
RESERVED = set('"&[]^_`{|}~@$*=;<>')
TAG = re.compile(r"^(<\d{3}\.\d{3}>) ?(.*)$")


def keys(lines):
    out = []
    for l in lines:
        m = TAG.match(l)
        if m:
            out.append(m.group(1))
        elif l.startswith("####"):
            out.append(l.strip())
    return out


def main():
    name = sys.argv[1].upper()
    only_check = "--check" in sys.argv
    dst = os.path.join(ROOT, "script_ptbr", name + ".txt")
    if not only_check:
        parts = sorted(glob.glob(os.path.join(ROOT, "script_ptbr", "_parts", name + "_[0-9][0-9].txt")))
        if not parts:
            sys.exit("nenhuma parte encontrada")
        if os.path.exists(dst) and os.path.getmtime(dst) > max(os.path.getmtime(p) for p in parts) and "--force" not in sys.argv:
            sys.exit("o roteiro montado é mais novo que as partes (já foi corrigido); use --check ou --force")
        lines = []
        for p in parts:
            lines += open(p, encoding="utf-8").read().splitlines()
        lines = [re.sub(r" +\{n\}", "{n}", l).rstrip() for l in lines]
        open(dst, "w", encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")
        print("montado:", dst, "de", len(parts), "partes")
    lines = open(dst, encoding="utf-8").read().splitlines()
    en = open(os.path.join(ROOT, "script_en", name + ".txt"), encoding="utf-8").read().splitlines()
    ek, pk = keys(en), keys(lines)
    bad = 0
    for i in range(max(len(ek), len(pk))):
        a = ek[i] if i < len(ek) else None
        b = pk[i] if i < len(pk) else None
        if a != b:
            print("TAG DIFERENTE #%d: en=%s pt=%s" % (i, a, b))
            bad += 1
            if bad > 5:
                break
    probs = 0
    for l in lines:
        m = TAG.match(l)
        if not m:
            continue
        t = m.group(2).replace("{n}", "").replace("\\D", "")
        badc = sorted({c for c in t if c in RESERVED or (ord(c) > 0x7E and c not in ACCENTS and c not in STRIP_OK)})
        if badc:
            print("CARACTERE %s em %s" % ("".join(badc), l))
            probs += 1
    print("tags en=%d pt=%d divergencias=%d caracteres_ruins=%d" % (len(ek), len(pk), bad, probs))
    sys.exit(1 if bad or probs else 0)


if __name__ == "__main__":
    main()
