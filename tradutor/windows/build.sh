#!/bin/sh
# Compila o tradutor para Windows (llvm-mingw). Uso: TOOLCHAIN=/caminho/llvm-mingw sh build.sh
set -e
cd "$(dirname "$0")"
TC="${TOOLCHAIN:-/d/Sayuki/Toolchain}"
mkdir -p out
"$TC/bin/x86_64-w64-mingw32-windres" tradutor.rc -O coff -o out/tradutor.res
"$TC/bin/x86_64-w64-mingw32-clang" -O2 -Wall -Wextra -municode -mwindows -static \
  -I../core tradutor.c ../core/sy_ptbr.c out/tradutor.res \
  -lcomdlg32 -lshell32 -lole32 -lgdi32 -luser32 -o out/Saiyuki-PTBR-Tradutor.exe
"$TC/bin/llvm-strip" out/Saiyuki-PTBR-Tradutor.exe
ls -l out/Saiyuki-PTBR-Tradutor.exe
