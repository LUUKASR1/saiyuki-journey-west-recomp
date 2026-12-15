"""Lista ou extrai arquivos do ISO dentro do BIN MODE2/2352.

Uso:
  python -I saiyuki_iso.py <bin> list
  python -I saiyuki_iso.py <bin> get <CAMINHO ISO> <saída>
  python -I saiyuki_iso.py <bin> extract <pasta>     (todos os arquivos, ex.: extracted/)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from saiyuki_patch import read_user, find_file  # noqa: E402


def walk(f, lba, size, prefix=""):
    d = read_user(f, lba, (size + 2047) // 2048)
    p = 0
    while p < len(d):
        ln = d[p]
        if ln == 0:
            p = (p // 2048 + 1) * 2048
            continue
        rec = d[p:p + ln]
        nl = rec[32]
        nm = rec[33:33 + nl]
        flb, fsz = int.from_bytes(rec[2:6], "little"), int.from_bytes(rec[10:14], "little")
        if nm not in (b"\0", b"\1"):
            name = nm.decode("ascii", "replace").split(";")[0]
            if rec[25] & 2:
                yield from walk(f, flb, fsz, prefix + name + "/")
            else:
                yield prefix + name, flb, fsz
        p += ln


def main():
    a = sys.argv[1:]
    with open(a[0], "rb") as f:
        if a[1] == "list":
            pvd = read_user(f, 16)
            rec = pvd[156:190]
            root = int.from_bytes(rec[2:6], "little"), int.from_bytes(rec[10:14], "little")
            for name, lba, size in walk(f, *root):
                print(f"{lba:7d} {size:10d} {name}")
        elif a[1] == "get":
            lba, size = find_file(f, a[2])
            data = read_user(f, lba, (size + 2047) // 2048)[:size]
            os.makedirs(os.path.dirname(os.path.abspath(a[3])), exist_ok=True)
            open(a[3], "wb").write(data)
            print(f"{a[2]}: LBA {lba}, {size} bytes -> {a[3]}")
        elif a[1] == "extract":
            pvd = read_user(f, 16)
            rec = pvd[156:190]
            root = int.from_bytes(rec[2:6], "little"), int.from_bytes(rec[10:14], "little")
            for name, lba, size in list(walk(f, *root)):
                out = os.path.join(a[2], *name.split("/"))
                os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
                open(out, "wb").write(read_user(f, lba, (size + 2047) // 2048)[:size])
                print(f"{name}: {size} bytes")


if __name__ == "__main__":
    main()
