"""Textos do executável (SLUS_013.81) do Saiyuki: extração e inserção com realocação.

Uso:
  python -I saiyuki_exetext.py extract                -> script_en/SLUS_013.81.txt + tools/_exe_refs.json
  python -I saiyuki_exetext.py insert [--check]       -> build_ptbr/files/SLUS_013.81 e BIN/*.BIN alterados

Formato das linhas:  <OFF> texto     (OFF = offset no arquivo, hex)
  <OFF!N>  = string fixa (referência de código ou desconhecida): a tradução precisa caber em N bytes.
  Tokens: {n} quebra de linha, {e} ESC (0x1B, ex.: {e}ML00003 = janela/retrato, {e}C5 = cor), {xHH} byte cru.
  Linha igual ao inglês ou ausente = mantém o original.

Regras de inserção:
  - Strings só com ponteiros de dados (SLUS e overlays BIN) são "móveis": todas são reempacotadas
    (com deduplicação) no espaço que elas mesmas ocupavam, e os ponteiros são reescritos.
  - Strings com referência por código (lui/addiu), no meio, ou sem referência ficam no lugar e precisam caber.
  - Nomes de itens, armas, golpes, magias e personagens (tabelas 0xC3C3C-0xC50F4 e 0xC5100-0xC5738) não entram no roteiro.
"""
import glob, json, os, re, struct, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
X = os.path.join(ROOT, "extracted")
OUT = os.path.join(ROOT, "build_ptbr", "files")
EN_TXT = os.path.join(ROOT, "script_en", "SLUS_013.81.txt")
PT_TXT = os.path.join(ROOT, "script_ptbr", "SLUS_013.81.txt")
REFS = os.path.join(ROOT, "tools", "_exe_refs.json")
BASE = 0x80010000 - 0x800
LO, HI = 0xB3000, 0xDC000
NAME_RANGES = [(0xC3C3C, 0xC50F4), (0xC5100, 0xC5738)]
ALIGN = 4

CHARMAP = {"á": 0x5B, "à": 0x5D, "â": 0x5E, "ã": 0x5F, "é": 0x60, "ê": 0x7B, "í": 0x7C, "ó": 0x7D, "ô": 0x7E,
           "õ": 0x40, "ú": 0x24, "ç": 0x2A, "É": 0x3D, "Á": 0x3B, "Í": 0x22, "Ó": 0x3C, "Ú": 0x3E, "À": 0x26}
RESERVED = set(b'"&[]^_`{|}~@$*=;<>')
STRIP = {"Â": "A", "Ê": "E", "Ô": "O", "Ã": "A", "Õ": "O", "Ç": "C"}
OKB = set(range(0x20, 0x7F)) | {0x0A, 0x1B}


def scan(slus):
    strings, i = [], LO
    while i < HI:
        if slus[i] in OKB:
            j = i
            while j < HI and slus[j] in OKB:
                j += 1
            if j < HI and slus[j] == 0 and j - i >= 2:
                strings.append((i, j))
            i = j + 1
        else:
            i += 1
    return strings


def find_refs(slus, strings):
    starts = {o + BASE: o for o, _ in strings}
    inside = {}
    for o, e in strings:
        for k in range(o + 1, e + 1):
            inside[k + BASE] = o
    files = {"SLUS_013.81": (slus, 0x800, 0xB3000)}
    for p in sorted(glob.glob(os.path.join(X, "BIN", "SAI*.BIN"))):
        d = open(p, "rb").read()
        files["BIN/" + os.path.basename(p)] = (d, 0, len(d) & ~3)
    refs = collections.defaultdict(lambda: {"d": [], "c": 0, "mid": 0})
    for name, (d, c0, c1) in files.items():
        for k in range(0, len(d) - 3, 4):
            v = struct.unpack_from("<I", d, k)[0]
            if v in starts:
                refs[starts[v]]["d"].append([name, k])
            elif v in inside:
                refs[inside[v]]["mid"] += 1
        for k in range(c0, c1, 4):
            ins = struct.unpack_from("<I", d, k)[0]
            if ins >> 26 != 0x0F:
                continue
            rt, hi = (ins >> 16) & 31, ins & 0xFFFF
            if not 0x800C <= hi <= 0x800F:
                continue
            for m in range(1, 64):
                q = k + 4 * m
                if q >= c1:
                    break
                i2 = struct.unpack_from("<I", d, q)[0]
                op, rs, rt2 = i2 >> 26, (i2 >> 21) & 31, (i2 >> 16) & 31
                if op in (0x09, 0x0D) and rs == rt:
                    lo = i2 & 0xFFFF
                    a = ((hi << 16) + (lo - 0x10000 if (op == 0x09 and lo & 0x8000) else lo)) & 0xFFFFFFFF
                    if a in starts:
                        refs[starts[a]]["c"] += 1
                    elif a in inside:
                        refs[inside[a]]["mid"] += 1
                if op == 0x0F and rt2 == rt:
                    break
    return refs


def cap_of(slus, o, e):
    """bytes disponíveis no lugar: o texto + zeros até o próximo múltiplo de ALIGN (menos o terminador)."""
    k = e
    lim = (e + ALIGN) & ~(ALIGN - 1)
    while k < lim and k < len(slus) and slus[k] == 0:
        k += 1
    return k - o - 1


def to_txt(b):
    out = []
    for c in b:
        if c == 0x0A:
            out.append("{n}")
        elif c == 0x1B:
            out.append("{e}")
        elif c in (0x7B, 0x7D) or c >= 0x7F:
            out.append("{x%02X}" % c)
        else:
            out.append(chr(c))
    return "".join(out)


TOK = re.compile(r"\{n\}|\{e\}|\{x([0-9A-Fa-f]{2})\}")


def encode(s, where=""):
    out, i = bytearray(), 0
    while i < len(s):
        m = TOK.match(s, i)
        if m:
            t = m.group(0)
            out.append(0x0A if t == "{n}" else 0x1B if t == "{e}" else int(m.group(1), 16))
            i = m.end()
            continue
        ch = s[i]
        if ch in CHARMAP:
            out.append(CHARMAP[ch])
        elif ch in STRIP:
            out.append(ord(STRIP[ch]))
        elif 0x20 <= ord(ch) < 0x7F:
            if ord(ch) in RESERVED:
                raise ValueError("%s: caractere reservado %r em %r" % (where, ch, s))
            out.append(ord(ch))
        else:
            raise ValueError("%s: caractere sem glifo %r em %r" % (where, ch, s))
        i += 1
    return bytes(out)


def is_name(o):
    return any(a <= o < b for a, b in NAME_RANGES)


def load(p):
    d = {}
    for l in open(p, encoding="utf-8").read().splitlines():
        m = re.match(r"^<([0-9A-F]{5})(?:!\d+)?> ?(.*)$", l)
        if m:
            d[int(m.group(1), 16)] = m.group(2)
    return d


def extract():
    slus = open(os.path.join(X, "SLUS_013.81"), "rb").read()
    strings = scan(slus)
    refs = find_refs(slus, strings)
    meta, lines, bad = {}, ["# Textos do SLUS_013.81. <OFF!N> = fixa, cabe em N bytes. Ver tools/saiyuki_exetext.py"], []
    for o, e in strings:
        r = refs.get(o, {"d": [], "c": 0, "mid": 0})
        movable = bool(r["d"]) and r["c"] == 0 and r["mid"] == 0
        cap = cap_of(slus, o, e)
        meta[o] = {"end": e, "cap": cap, "movable": movable, "d": r["d"]}
        raw = slus[o:e]
        if is_name(o):
            if any(c in RESERVED for c in raw):
                bad.append("%05X %s" % (o, to_txt(raw)))
            continue
        if not re.search(rb"[A-Za-z]{2}", raw.replace(b"\x1b", b" ")):
            continue
        key = "%05X" % o if movable else "%05X!%d" % (o, cap)
        lines.append("<%s> %s" % (key, to_txt(raw)))
    open(EN_TXT, "w", encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")
    json.dump({"%05X" % k: v for k, v in meta.items()}, open(REFS, "w"))
    nm = sum(1 for v in meta.values() if v["movable"])
    print("strings=%d no_roteiro=%d moveis=%d fixas=%d" % (len(strings), len(lines) - 1, nm, len(strings) - nm))
    if bad:
        print("nomes (mantidos em inglês) com caractere que a fonte PT-BR troca por acento:")
        print("\n".join(bad))


def insert(check):
    orig = open(os.path.join(X, "SLUS_013.81"), "rb").read()
    meta = {int(k, 16): v for k, v in json.load(open(REFS)).items()}
    # parte do SLUS já gerado (larguras da fonte PT-BR) e restaura do original a área de textos e os ponteiros
    built = os.path.join(OUT, "SLUS_013.81")
    slus = bytearray(open(built, "rb").read() if os.path.exists(built) else orig)
    slus[LO:HI] = orig[LO:HI]
    for v in meta.values():
        for fname, k in v["d"]:
            if fname == "SLUS_013.81":
                slus[k:k + 4] = orig[k:k + 4]
    en = load(EN_TXT)
    pt = load(PT_TXT) if os.path.exists(PT_TXT) else {}
    ovl = {}
    errs, final = [], {}
    for o, v in meta.items():
        raw = bytes(slus[o:v["end"]])
        t = pt.get(o)
        if t is None or t == en.get(o):
            final[o] = raw
            continue
        try:
            final[o] = encode(t, "%05X" % o)
        except ValueError as ex:
            errs.append(str(ex))
            final[o] = raw
    # strings reservadas que ficaram em inglês (renderizam como acento)
    warn = [o for o, b in final.items() if b == bytes(slus[o:meta[o]["end"]]) and any(c in RESERVED for c in b)
            and not is_name(o) and o in en]
    # fixas
    over = []
    for o, v in meta.items():
        if not v["movable"] and len(final[o]) > v["cap"]:
            over.append("%05X: %d > %d bytes  %s" % (o, len(final[o]), v["cap"], to_txt(final[o])))
    # móveis: libera todos os espaços e reempacota com deduplicação
    mov = sorted(o for o, v in meta.items() if v["movable"])
    free = []
    for o in mov:
        free.append([o, o + meta[o]["cap"] + 1])
    free.sort()
    merged = []
    for a, b in free:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    total = sum(b - a for a, b in merged)
    uniq = {}
    for o in mov:
        uniq.setdefault(final[o], []).append(o)
    need = sum(((len(b) + 1 + ALIGN - 1) // ALIGN) * ALIGN for b in uniq)
    place = {}
    holes = [[a, b] for a, b in merged]
    for b in sorted(uniq, key=len, reverse=True):
        n = len(b) + 1
        for h in holes:
            a = (h[0] + ALIGN - 1) & ~(ALIGN - 1)
            if a + n <= h[1]:
                place[b] = a
                h[0] = a + n
                break
        else:
            errs.append("sem espaço para string móvel (%d bytes): %s" % (n, to_txt(b)))
    print("móveis: %d strings, %d únicas, espaço %d bytes, necessário ~%d bytes (sobra %d)"
          % (len(mov), len(uniq), total, need, total - need))
    print("fixas acima do limite: %d | erros: %d | strings em inglês com caractere reservado: %d"
          % (len(over), len(errs), len(warn)))
    for x in over:
        print("  CABE NÃO", x)
    for x in errs:
        print("  ERRO", x)
    if check or over or errs:
        if warn:
            print("  reservados sem tradução:", " ".join("%05X" % o for o in warn[:60]))
        return 1 if (over or errs) else 0
    # escreve
    for a, b in merged:
        slus[a:b] = bytes(b - a)
    for o, v in meta.items():
        if not v["movable"]:
            e = o + v["cap"] + 1
            slus[o:e] = final[o] + bytes(e - o - len(final[o]))
    for b, a in place.items():
        slus[a:a + len(b)] = b
        slus[a + len(b)] = 0
    for o in mov:
        newaddr = place[final[o]] + BASE
        for fname, k in meta[o]["d"]:
            if fname == "SLUS_013.81":
                struct.pack_into("<I", slus, k, newaddr)
            else:
                if fname not in ovl:
                    ovl[fname] = bytearray(open(os.path.join(X, fname), "rb").read())
                struct.pack_into("<I", ovl[fname], k, newaddr)
    open(os.path.join(OUT, "SLUS_013.81"), "wb").write(slus)
    for fname, d in ovl.items():
        os.makedirs(os.path.dirname(os.path.join(OUT, fname)), exist_ok=True)
        open(os.path.join(OUT, fname), "wb").write(d)
    print("ok -> SLUS_013.81", " ".join(sorted(ovl)))
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "extract":
        extract()
    else:
        sys.exit(insert("--check" in sys.argv))
