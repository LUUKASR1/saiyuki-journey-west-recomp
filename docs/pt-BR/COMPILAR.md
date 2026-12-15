# Compilar — tradução, port para PC e APK

[🇧🇷 Português](COMPILAR.md) · [🇺🇸 English](../en/BUILD.md) · [🇪🇸 Español](../es/COMPILAR.md) · [⬅ Voltar ao README](../../README.md)

Este guia é para quem quer gerar tudo do zero. Para só jogar, use as [releases](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases) e o [guia](GUIA.md).
Os detalhes dos formatos do jogo (texto, fonte, gráficos, ponteiros) estão em [TECNICO.md](../TECNICO.md).

## Requisitos

| Para | Precisa de |
|---|---|
| Tudo | Git, Python 3.12 com Pillow (`pip install pillow`) e o disco **Saiyuki - Journey West (USA).bin** (SHA-1 `c945fb36…`) |
| Texto | Windows PowerShell 5.1 (`tools/saiyuki_text.ps1`) |
| PC | CMake 3.20+, Ninja e [llvm-mingw](https://github.com/mstorsjo/llvm-mingw) (clang 22, UCRT) |
| Android | Android SDK com NDK r28c, plataforma android-35 e build-tools 35.0.1; JDK 17; SDL 3.4.10 compilado para arm64 |
| Cenário HD (opcional) | [Real-ESRGAN ncnn-vulkan](https://github.com/xinntao/Real-ESRGAN/releases) |

## 1. Clonar

```powershell
git clone --recursive https://github.com/LUUKASR1/saiyuki-journey-west-recomp.git
cd saiyuki-journey-west-recomp
powershell -ExecutionPolicy Bypass -File SaiyukiRecomp\patches\apply.ps1
```

O `apply.ps1` aplica nos submódulos `psxrecomp` e `recomp-ui` as mudanças do remaster: texturas e texto em HD, controle de toque, menus em três idiomas, entre outras. No Linux ou no Git Bash, use `sh SaiyukiRecomp/patches/apply.sh`.

## 2. Gerar o disco PT-BR

Coloque o `.bin` original na raiz do repositório e rode, na ordem:

```powershell
python -I tools/saiyuki_iso.py "Saiyuki - Journey West (USA).bin" extract extracted
python -I tools/saiyuki_ptbr_font.py extracted/GRP/FONT.GRP extracted/SLUS_013.81 build_ptbr/files
python -I tools/saiyuki_exetext.py insert
foreach ($n in 'ABEVENT','MSEVENT','BBEVENT','MBEVENT','EBEVENT') { foreach ($g in 'M','F') {
  tools/saiyuki_text.ps1 -Mode insert -File "extracted/DATA/$n$g.DAT" -Txt "script_ptbr/$n$g.txt" -Out "build_ptbr/files/DATA/$n$g.DAT" } }
python -I tools/saiyuki_grp.py build
python -I tools/saiyuki_patch.py "Saiyuki - Journey West (USA).bin" "build_ptbr/Saiyuki - Journey West (PT-BR).bin" build_ptbr/files
```

O último passo grava os arquivos no mesmo lugar do disco, recalcula EDC/ECC e cria o `.cue`.
Para gerar o patch: `python -I tools/saiyuki_ppf.py make "<original>.bin" "build_ptbr/Saiyuki - Journey West (PT-BR).bin" "<saída>.ppf"`.

## 3. Port para Windows

```powershell
python -I tools/saiyuki_hdfont.py build_ptbr/files/GRP/FONT.GRP SaiyukiRecomp/src/saiyuki_hdfont.h
$env:PSXRECOMP_TOOLCHAIN_DIR = "C:\llvm-mingw"          # pasta do llvm-mingw
$env:PATH = "$env:PSXRECOMP_TOOLCHAIN_DIR\bin;$env:PATH"
python SaiyukiRecomp/psxrecomp/tools/title.py build --project-root SaiyukiRecomp --mode quick --disc "build_ptbr/Saiyuki - Journey West (PT-BR).cue"
```

- O `saiyuki_hdfont.py` gera a fonte do "Texto em HD". Ele usa as fontes Segoe UI Semibold e Bahnschrift do Windows.
- O modo `quick` usa a OpenBIOS. O executável sai em `SaiyukiRecomp/build/quick/`. Copie para lá `libc++.dll` e `libunwind.dll` da pasta `bin` do llvm-mingw.
- Depois da primeira configuração, `cmake --build SaiyukiRecomp/build/quick` recompila só o que mudou.
- Para habilitar o Vulkan, aponte `VULKAN_SDK` para um SDK do Vulkan antes de configurar.

## 4. Texturas em HD (opcional)

As texturas HD são tiradas da arte do jogo, por isso não ficam no repositório. Cada um gera as suas:

1. No jogo, ligue F10 → Mods → Texturas em HD → **Capturar texturas** e jogue pelas áreas desejadas. As capturas vão para `hud_pack/dumps`.
2. HUD e retratos:
   ```powershell
   python -I tools/saiyuki_hudhd.py SaiyukiRecomp/mods/preloaded/packages/saiyuki.remaster/1.0.0/hud_pack
   ```
3. Cenário, com Real-ESRGAN:
   ```powershell
   $pack = "SaiyukiRecomp/mods/preloaded/packages/saiyuki.remaster/1.0.0/hud_pack"
   python -I tools/saiyuki_scenehd.py "$pack/replacements/scenery" "$pack/dumps" --exclude "$pack/replacements/hud" --alpha-list SaiyukiRecomp/hud_hd/scenery_alpha.txt --esrgan C:\realesrgan\realesrgan-ncnn-vulkan.exe --only-new
   ```
   O `scenery_alpha.txt` lista as texturas com transparência que também entram (árvores, arbustos).

## 5. APK para Android

```bash
# Git Bash, dentro de SaiyukiRecomp/. Configuração inicial (uma vez):
cmake -S . -B build/android -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29 -DSDL3_DIR=<sdl3-arm64>/lib/cmake/SDL3
cp -r build/quick/generated/bios build/android/generated/      # OpenBIOS gerada no build do PC
cmake --build build/android
ANDROID_TOOLS=/c/android bash android/build_apk.sh            # -> android/out/SaiyukiRemaster.apk
```

- `ANDROID_TOOLS` é a pasta com `sdk/`, `jdk-17/`, `SDL3-3.4.10/` (código) e `sdl3-arm64/` (SDL compilado).
- O APK sai assinado com uma chave de depuração (`android/debug.keystore`), criada na primeira vez.
- Para instalar pelo USB: `android/install_android.ps1`. Mais detalhes em [SaiyukiRecomp/android/README.md](../../SaiyukiRecomp/android/README.md).

## Estrutura

```
script_ptbr/          tradução (roteiros .txt, textos do EXE, gráficos em GRP.tsv)
tools/                ferramentas de texto, fonte, gráficos, disco, PPF e HD
SaiyukiRecomp/
  src/                código do remaster (60 fps, texto em HD, HUD)
  mods/               pacote saiyuki.remaster (opções do F10 → Mods)
  android/            Activity, controle de toque e script do APK
  launcher_assets/    tema do menu no estilo do jogo
  assets/             ícone do exe e da janela (tools/saiyuki_icon.py)
  patches/            mudanças nos submódulos psxrecomp e recomp-ui
  psxrecomp/          submódulo: recompilador e runtime
  recomp-ui/          submódulo: launcher e menus
```
