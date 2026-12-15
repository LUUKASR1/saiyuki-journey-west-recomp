"""Mapeia strings ASCII do SLUS e todas as referências (SLUS + overlays BIN): ponteiros de dados e pares lui/addiu|ori."""
import struct, sys, collections, glob, os, json

X = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "extracted")
slus = open(os.path.join(X, "SLUS_013.81"), "rb").read()
BASE = 0x80010000 - 0x800
LO, HI = 0xB3000, 0xDC000
ok = set(range(0x20, 0x7F)) | {0x0A, 0x1B}
strings = []
i = LO
while i < HI:
    if slus[i] in ok:
        j = i
        while j < HI and slus[j] in ok:
            j += 1
        if j < HI and slus[j] == 0 and j - i >= 2:
            strings.append((i, j))
        i = j + 1
    else:
        i += 1
starts = {o + BASE: o for o, _ in strings}
inside = {}  # qualquer endereço dentro de uma string -> início (para ponteiros no meio)
for o, e in strings:
    for k in range(o + 1, e):
        inside[k + BASE] = o + BASE

files = {"SLUS": (slus, 0x800, 0xB3000)}
for p in glob.glob(os.path.join(X, "BIN", "SAI*.BIN")):
    d = open(p, "rb").read()
    files[os.path.basename(p)] = (d, 0, len(d) & ~3)

dref = collections.defaultdict(list)
cref = collections.defaultdict(list)
mid = collections.defaultdict(list)
for name, (d, c0, c1) in files.items():
    for k in range(0, len(d) - 3, 4):
        v = struct.unpack_from("<I", d, k)[0]
        if v in starts:
            dref[v].append((name, k))
        elif v in inside:
            mid[inside[v]].append((name, k, v))
    for k in range(c0, c1, 4):
        ins = struct.unpack_from("<I", d, k)[0]
        if ins >> 26 != 0x0F:
            continue
        rt = (ins >> 16) & 31
        hi = ins & 0xFFFF
        if hi < 0x800C or hi > 0x800F:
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
                    cref[a].append((name, k, q))
                elif a in inside:
                    mid[inside[a]].append((name, q, a))
            if op == 0x0F and rt2 == rt:
                break

out = []
for o, e in strings:
    a = o + BASE
    out.append({"off": o, "len": e - o, "s": slus[o:e].decode("latin-1"),
                "d": dref.get(a, []), "c": cref.get(a, []), "mid": mid.get(a, [])})
json.dump(out, open(sys.argv[1], "w"), indent=0)
n = len(out)
nd = sum(1 for r in out if r["d"]); nc = sum(1 for r in out if r["c"]); nn = sum(1 for r in out if not r["d"] and not r["c"])
nm = sum(1 for r in out if r["mid"])
print("strings=%d dados=%d codigo=%d sem_ref=%d com_ref_no_meio=%d" % (n, nd, nc, nn, nm))
by = collections.Counter()
for r in out:
    for x in r["d"]: by["d:" + x[0]] += 1
    for x in r["c"]: by["c:" + x[0]] += 1
print(dict(by))
