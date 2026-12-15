"""PPF 3.0 do Saiyuki PT-BR.

  criar:    python -I saiyuki_ppf.py make  <bin original> <bin PT-BR> <saida.ppf>
  aplicar:  python -I saiyuki_ppf.py apply <bin original> <patch.ppf> <bin saida>

O PPF 3.0 (PPF-O-Matic, Rom Patcher JS e outros) troca bytes no lugar, então os
dois discos precisam ter o mesmo tamanho. O bloco de validação do formato fica
desligado; no lugar dele o `make` grava `<saida>.ppf.sha1` com o SHA-1 do
original e do resultado, e o `apply` confere os dois quando esse arquivo existe.
"""
import hashlib
import os
import struct
import sys

DESC = b"Saiyuki: Journey West - Traducao PT-BR"
CHUNK = 1 << 20


def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def make(orig, new, out):
    if os.path.getsize(orig) != os.path.getsize(new):
        raise SystemExit("os discos têm tamanhos diferentes; PPF 3.0 não cobre isso")
    recs = 0
    changed = 0
    with open(orig, "rb") as fa, open(new, "rb") as fb, open(out, "wb") as fo:
        fo.write(b"PPF30" + bytes([2]) + DESC.ljust(50, b" ") + bytes([0, 0, 0, 0]))
        base = 0
        while True:
            a = fa.read(CHUNK)
            b = fb.read(CHUNK)
            if not a:
                break
            if a != b:
                i, n = 0, len(a)
                while i < n:
                    if a[i] == b[i]:
                        i += 1
                        continue
                    j = i
                    # junta diferenças próximas (até 8 bytes iguais) num registro de até 255
                    k = i
                    while k < n and k - j < 255:
                        if a[k] != b[k]:
                            k += 1
                            continue
                        m = k
                        while m < n and m - k < 8 and a[m] == b[m]:
                            m += 1
                        if m < n and m - k < 8 and m - j < 255:
                            k = m
                        else:
                            break
                    fo.write(struct.pack("<QB", base + j, k - j) + b[j:k])
                    recs += 1
                    changed += k - j
                    i = k
            base += len(a)
    with open(out + ".sha1", "w", encoding="utf-8") as f:
        f.write("original %s\nptbr %s\n" % (sha1(orig), sha1(new)))
    print("%s: %d registros, %d bytes trocados, %d bytes" % (out, recs, changed, os.path.getsize(out)))


def apply(orig, ppf, out):
    hashes = {}
    if os.path.exists(ppf + ".sha1"):
        for line in open(ppf + ".sha1", encoding="utf-8"):
            k, v = line.split()
            hashes[k] = v
        if sha1(orig) != hashes["original"]:
            raise SystemExit("o bin original não é o Saiyuki - Journey West (USA) esperado")
    with open(ppf, "rb") as f:
        data = f.read()
    if data[:5] != b"PPF30" or data[5] != 2:
        raise SystemExit("não é um PPF 3.0")
    blockcheck, undo = data[57], data[58]
    p = 60 + (1024 if blockcheck else 0)
    with open(orig, "rb") as fi, open(out, "wb") as fo:
        for b in iter(lambda: fi.read(CHUNK), b""):
            fo.write(b)
    with open(out, "r+b") as fo:
        while p < len(data):
            off, n = struct.unpack_from("<QB", data, p)
            p += 9
            fo.seek(off)
            fo.write(data[p:p + n])
            p += n * (2 if undo else 1)
    if hashes and sha1(out) != hashes["ptbr"]:
        raise SystemExit("resultado diferente do esperado")
    cue = os.path.splitext(out)[0] + ".cue"
    with open(cue, "w", encoding="utf-8", newline="\r\n") as f:
        f.write('FILE "%s" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n' % os.path.basename(out))
    print("ok: %s%s" % (out, " (SHA-1 conferido)" if hashes else ""))


if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] not in ("make", "apply"):
        raise SystemExit(__doc__)
    (make if sys.argv[1] == "make" else apply)(*sys.argv[2:])
