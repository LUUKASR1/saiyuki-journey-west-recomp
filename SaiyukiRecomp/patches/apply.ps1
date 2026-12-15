# Aplica as mudanças do remaster nos motores (psxrecomp e recomp-ui).
# Rode uma vez depois de "git submodule update --init --recursive".
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
foreach ($m in 'psxrecomp', 'recomp-ui') {
    git -C (Join-Path $root $m) apply --whitespace=nowarn (Join-Path $PSScriptRoot "$m.patch")
    Write-Host "$m: patch aplicado"
}
