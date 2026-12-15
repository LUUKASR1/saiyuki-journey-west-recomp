"""Cliente mínimo do servidor de depuração do PSXRecomp (porta 4370) para o projeto Saiyuki.

Uso:
  python -I dbg.py press <botao>[+<botao>...] [frames]   botões: start select up down left right x o tri sq l1 r1 l2 r2
  python -I dbg.py seq "<b1>,<b2>,..." [pausa_s]          aperta em sequência
  python -I dbg.py ram <saida.bin>                        dump dos 2 MB de RAM
  python -I dbg.py peek <addr_hex> <len>                  lê RAM (hex)
  python -I dbg.py poke <addr_hex> <hexbytes>             escreve RAM
O controle é ativo em baixo: solto = 0xFFFF.
"""
import json, socket, sys, time

PORT = 4370
BTN = {"select": 0x0001, "start": 0x0008, "up": 0x0010, "right": 0x0020, "down": 0x0040, "left": 0x0080,
       "l2": 0x0100, "r2": 0x0200, "l1": 0x0400, "r1": 0x0800, "tri": 0x1000, "o": 0x2000, "x": 0x4000, "sq": 0x8000}


def cmd(d, timeout=30):
    s = socket.create_connection(("127.0.0.1", PORT), timeout)
    s.sendall((json.dumps(d) + "\n").encode())
    buf = b""
    while not buf.endswith(b"\n"):
        c = s.recv(1 << 22)
        if not c:
            break
        buf += c
    s.close()
    return json.loads(buf)


def press(names, frames=6):
    mask = 0
    for n in names.split("+"):
        mask |= BTN[n]
    return cmd({"cmd": "press", "buttons": 0xFFFF & ~mask, "frames": frames})


def read_ram(addr, n):
    r = cmd({"cmd": "read_ram", "addr": addr, "len": n}, timeout=60)
    data = r.get("hex") or r.get("data")
    if data is None:
        raise SystemExit("read_ram falhou: %s" % str(r)[:200])
    return bytes.fromhex(data)


def write_ram(addr, data):
    """write_bulk: addr em hex (string), até 1024 bytes por chamada."""
    for i in range(0, len(data), 1024):
        r = cmd({"cmd": "write_bulk", "addr": "0x%08X" % (addr + i), "hex": data[i:i + 1024].hex()})
        if not r.get("ok", False):
            raise SystemExit("write_bulk falhou: %s" % r)
    return {"ok": True, "bytes": len(data)}


def main(a):
    if a[0] == "press":
        print(press(a[1], int(a[2]) if len(a) > 2 else 6))
    elif a[0] == "seq":
        pause = float(a[2]) if len(a) > 2 else 1.0
        for b in a[1].split(","):
            press(b.strip())
            time.sleep(pause)
        print("ok")
    elif a[0] == "ram":
        out = bytearray()
        for off in range(0, 0x200000, 0x40000):
            out += read_ram(0x80000000 + off, 0x40000)
        open(a[1], "wb").write(out)
        print("ram %d bytes -> %s" % (len(out), a[1]))
    elif a[0] == "peek":
        print(read_ram(int(a[1], 16), int(a[2])).hex())
    elif a[0] == "poke":
        print(write_ram(int(a[1], 16), bytes.fromhex(a[2])))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
