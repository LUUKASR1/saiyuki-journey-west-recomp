"""Injeta arquivos (mesmo tamanho em setores) numa imagem BIN MODE2/2352 e recalcula EDC/ECC.

Uso:
  python -I saiyuki_patch.py <bin original> <bin saída> <pasta com arquivos> [--selftest]
A pasta espelha o ISO: ex. files/SLUS_013.81, files/GRP/FONT.GRP, files/DATA/ABEVENTM.DAT.
Só substitui conteúdo no lugar (sem mudar LBA/tamanho no diretório); falha se o arquivo novo for maior.
Gera também o .cue ao lado do .bin de saída.
"""
import os
import shutil
import sys

SECTOR = 2352

# ---- EDC/ECC (CD-ROM Mode 2 Form 1), tabelas padrão (ECMA-130) ----
ECC_F = [0] * 256
ECC_B = [0] * 256
EDC_LUT = [0] * 256
for i in range(256):
    j = ((i << 1) ^ (0x11D if i & 0x80 else 0)) & 0xFF
    ECC_F[i] = j
    ECC_B[i ^ j] = i
    e = i
    for _ in range(8):
        e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    EDC_LUT[i] = e


def edc(data):
    e = 0
    for b in data:
        e = (e >> 8) ^ EDC_LUT[(e ^ b) & 0xFF]
    return e


def ecc_block(sec, major_count, minor_count, major_mult, minor_inc, dest_off):
    size = major_count * minor_count
    src = sec[0xC:0xC + size]
    for major in range(major_count):
        index = (major >> 1) * major_mult + (major & 1)
        a = b = 0
        for _ in range(minor_count):
            t = src[index]
            index += minor_inc
            if index >= size:
                index -= size
            a ^= t
            b ^= t
            a = ECC_F[a]
        a = ECC_B[ECC_F[a] ^ b]
        sec[dest_off + major] = a
        sec[dest_off + major + major_count] = a ^ b


def fix_sector(sec):
    """Recalcula EDC e ECC de um setor Mode 2 Form 1 (bytearray de 2352)."""
    assert sec[15] == 2 and not (sec[18] & 0x20), "setor não é Mode 2 Form 1"
    sec[0x818:0x81C] = edc(sec[0x10:0x818]).to_bytes(4, "little")
    hdr = sec[12:16]
    sec[12:16] = b"\0\0\0\0"  # Mode 2: endereço zerado no cálculo do ECC
    ecc_block(sec, 86, 24, 2, 86, 0x81C)
    ecc_block(sec, 52, 43, 86, 88, 0x8C8)
    sec[12:16] = hdr


# ---- ISO9660 ----
def read_user(f, lba, n=1):
    out = bytearray()
    for k in range(n):
        f.seek((lba + k) * SECTOR + 24)
        out += f.read(2048)
    return bytes(out)


def find_file(f, path):
    pvd = read_user(f, 16)
    rec = pvd[156:156 + 34]
    lba, size = int.from_bytes(rec[2:6], "little"), int.from_bytes(rec[10:14], "little")
    parts = path.upper().replace("\\", "/").split("/")
    for depth, name in enumerate(parts):
        d = read_user(f, lba, (size + 2047) // 2048)
        p, hit = 0, None
        while p < len(d):
            ln = d[p]
            if ln == 0:
                p = (p // 2048 + 1) * 2048
                continue
            nm = d[p + 33:p + 33 + d[p + 32]].decode("ascii", "replace").split(";")[0]
            if nm == name:
                hit = d[p:p + ln]
                break
            p += ln
        if hit is None:
            raise SystemExit(f"não achei {path} no ISO")
        lba, size = int.from_bytes(hit[2:6], "little"), int.from_bytes(hit[10:14], "little")
    return lba, size


def main():
    a = sys.argv[1:]
    src, dst, root = a[0], a[1], a[2]
    with open(src, "rb") as f:
        if "--selftest" in a:  # recalcula setores originais e compara com o disco
            for lba in (16, 22038, 203356, 203357):
                f.seek(lba * SECTOR)
                s = bytearray(f.read(SECTOR))
                orig = bytes(s)
                fix_sector(s)
                print(f"selftest LBA {lba}: {'OK' if bytes(s) == orig else 'DIFERENTE'}")
        jobs = []
        for dp, _, fs in os.walk(root):
            for fn in fs:
                full = os.path.join(dp, fn)
                iso = os.path.relpath(full, root).replace("\\", "/")
                lba, size = find_file(f, iso)
                data = open(full, "rb").read()
                if len(data) > ((size + 2047) // 2048) * 2048:
                    raise SystemExit(f"{iso}: {len(data)} bytes > espaço alocado {size}")
                jobs.append((iso, lba, size, data))
    shutil.copyfile(src, dst)
    with open(dst, "r+b") as f:
        for iso, lba, size, data in jobs:
            n = (len(data) + 2047) // 2048
            changed = 0
            for k in range(n):
                chunk = data[k * 2048:(k + 1) * 2048].ljust(2048, b"\0")
                f.seek((lba + k) * SECTOR)
                s = bytearray(f.read(SECTOR))
                if s[24:24 + 2048] == chunk:
                    continue
                s[24:24 + 2048] = chunk
                fix_sector(s)
                f.seek((lba + k) * SECTOR)
                f.write(s)
                changed += 1
            print(f"{iso}: LBA {lba}, {len(data)} bytes, {changed} setores alterados")
    cue = os.path.splitext(dst)[0] + ".cue"
    with open(cue, "w", newline="\r\n") as c:
        c.write(f'FILE "{os.path.basename(dst)}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    print("ok ->", dst, "+", os.path.basename(cue))


if __name__ == "__main__":
    main()
