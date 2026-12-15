# Instala o Saiyuki Remaster num celular Android conectado por USB
# (depuração USB ligada) e copia o disco PT-BR para a pasta do app.
$ErrorActionPreference = 'Stop'
$adb  = 'D:\Sayuki\Android\sdk\platform-tools\adb.exe'
$apk  = Join-Path $PSScriptRoot 'out\SaiyukiRemaster.apk'
$disc = 'D:\Sayuki\build_ptbr'
$dest = '/sdcard/Android/data/br.saiyuki.remaster/files/disc/'

& $adb wait-for-device
& $adb install -r $apk
# Abre e fecha o app uma vez para o Android criar a pasta de dados.
& $adb shell am start -n br.saiyuki.remaster/.SaiyukiActivity | Out-Null
Start-Sleep -Seconds 3
& $adb shell am force-stop br.saiyuki.remaster
& $adb shell mkdir -p $dest
Get-ChildItem $disc -File | Where-Object { $_.Extension -in '.cue', '.bin' } | ForEach-Object {
    & $adb push $_.FullName $dest
}
& $adb shell am start -n br.saiyuki.remaster/.SaiyukiActivity
Write-Host 'Pronto. Log do jogo: adb logcat -s SDL Saiyuki psxrecomp'
