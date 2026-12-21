#!/usr/bin/env python3
"""Pacote público do Saiyuki Remaster para Windows (zip portátil).

    python -I packaging/make_release.py [--build build/quick] [--out ../dist/release]

Monta, a partir de uma build pronta, o zip que vai para a release do GitHub e
que o RecompLauncher instala:
  Saiyuki-PTBR-Remaster-v<VERSION>-Windows-x64.zip
com o exe, as DLLs, assets (inclui ptbr.ppf), OpenBIOS, configs, mods,
recomplauncher.json e LEIA-ME.txt no topo. Nunca entram disco, BIOS da Sony,
saves, settings.toml, cache nem dumps de textura; o script confere isso no fim.
"""
import argparse, hashlib, os, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXE = "Saiyuki_-_Journey_West.exe"
TOP_FILES = [EXE, "libc++.dll", "libunwind.dll", "game.toml", "input.ini", "keybinds.ini"]
TREES = ["assets", "bios", "mods/bundled"]
FORBIDDEN_EXT = {".bin", ".cue", ".iso", ".img", ".chd", ".pbp", ".mcd", ".pst", ".psxrpl"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", default=str(ROOT / "build" / "quick"))
    ap.add_argument("--out", default=str(ROOT.parent / "dist" / "release"))
    a = ap.parse_args()
    build, out = Path(a.build), Path(a.out)
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    name = f"Saiyuki-PTBR-Remaster-v{version}-Windows-x64.zip"

    files = {}  # caminho no zip -> bytes ou Path
    for f in TOP_FILES:
        files[f] = build / f
    for t in TREES:
        for p in sorted((build / t).rglob("*")):
            if p.is_file():
                files[p.relative_to(build).as_posix()] = p
    files["mods/state.toml"] = ROOT / "packaging" / "release" / "state.toml"
    files["recomplauncher.json"] = ROOT / "packaging" / "recomplauncher.json"
    readme = (ROOT / "packaging" / "release" / "LEIA-ME.txt").read_text(encoding="utf-8")
    files["LEIA-ME.txt"] = readme.replace("@VERSION@", version).replace("\n", "\r\n").encode("utf-8")

    # Portões: build otimizada; nada do jogo além do código, nada do jogador.
    bad = []
    cache = build / "CMakeCache.txt"
    btype = ""
    if cache.is_file():
        for line in cache.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("CMAKE_BUILD_TYPE:"):
                btype = line.split("=", 1)[1].strip()
    if btype != "Release":
        bad.append(f"a build é '{btype or '?'}', não Release (cmake -DCMAKE_BUILD_TYPE=Release {build})")
    for arc, src in files.items():
        if isinstance(src, Path) and not src.is_file():
            bad.append(f"falta {src}")
        low = arc.lower()
        if (Path(low).suffix in FORBIDDEN_EXT and low != "bios/openbios.bin") or low.startswith(("disc/", "saves/", "cache/")) \
                or "/dumps/" in low or low in ("settings.toml", "bios.cfg", "disc.cfg"):
            bad.append(f"proibido: {arc}")
        if low.startswith("bios/") and low not in ("bios/openbios.bin", "bios/openbios.license"):
            bad.append(f"BIOS inesperada: {arc}")
    if "assets/ptbr.ppf" not in files:
        bad.append("falta assets/ptbr.ppf")
    if bad:
        print("PACOTE RECUSADO:\n  " + "\n  ".join(bad))
        return 1

    out.mkdir(parents=True, exist_ok=True)
    dest = out / name
    tmp = dest.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arc in sorted(files):
            src = files[arc]
            data = src if isinstance(src, bytes) else src.read_bytes()
            info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    os.replace(tmp, dest)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        n = len(z.namelist())
    sha = hashlib.sha256(dest.read_bytes()).hexdigest()
    print(f"{dest}\n  {n} arquivos, {dest.stat().st_size:,} bytes\n  SHA-256 {sha}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
