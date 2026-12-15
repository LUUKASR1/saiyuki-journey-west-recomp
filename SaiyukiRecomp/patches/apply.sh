#!/bin/sh
# Aplica as mudanças do remaster nos motores (psxrecomp e recomp-ui).
# Rode uma vez depois de "git submodule update --init --recursive".
set -e
here=$(cd "$(dirname "$0")" && pwd)
for m in psxrecomp recomp-ui; do
    git -C "$here/../$m" apply --whitespace=nowarn "$here/$m.patch"
    echo "$m: patch aplicado"
done
