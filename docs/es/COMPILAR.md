# Compilar — traducción, port para PC y APK

[🇧🇷 Português](../pt-BR/COMPILAR.md) · [🇺🇸 English](../en/BUILD.md) · [🇪🇸 Español](COMPILAR.md) · [⬅ Volver al README](../../README.md)

Esta guía genera todo desde cero. Para solo jugar, usa las [releases](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases) y la [guía](GUIA.md).
Los formatos del juego (texto, fuente, gráficos, punteros) están documentados en portugués en [TECNICO.md](../TECNICO.md).

## Requisitos

| Para | Necesitas |
|---|---|
| Todo | Git, Python 3.12 con Pillow (`pip install pillow`) y el disco **Saiyuki - Journey West (USA).bin** (SHA-1 `c945fb36…`) |
| Texto | Windows PowerShell 5.1 (`tools/saiyuki_text.ps1`) |
| PC | CMake 3.20+, Ninja y [llvm-mingw](https://github.com/mstorsjo/llvm-mingw) (clang 22, UCRT) |
| Android | Android SDK con NDK r28c, plataforma android-35 y build-tools 35.0.1; JDK 17; SDL 3.4.10 compilado para arm64 |
| Escenario HD (opcional) | [Real-ESRGAN ncnn-vulkan](https://github.com/xinntao/Real-ESRGAN/releases) |

## 1. Clonar

```powershell
git clone --recursive https://github.com/LUUKASR1/saiyuki-journey-west-recomp.git
cd saiyuki-journey-west-recomp
powershell -ExecutionPolicy Bypass -File SaiyukiRecomp\patches\apply.ps1
```

`apply.ps1` aplica a los submódulos `psxrecomp` y `recomp-ui` los cambios del remaster, como texturas y texto en HD, controles táctiles y menús en tres idiomas. En Linux o Git Bash, usa `sh SaiyukiRecomp/patches/apply.sh`.

## 2. Generar el disco PT-BR

Pon el `.bin` original en la raíz del repositorio y ejecuta, en orden:

```powershell
python -I tools/saiyuki_iso.py "Saiyuki - Journey West (USA).bin" extract extracted
python -I tools/saiyuki_ptbr_font.py extracted/GRP/FONT.GRP extracted/SLUS_013.81 build_ptbr/files
python -I tools/saiyuki_exetext.py insert
foreach ($n in 'ABEVENT','MSEVENT','BBEVENT','MBEVENT','EBEVENT') { foreach ($g in 'M','F') {
  tools/saiyuki_text.ps1 -Mode insert -File "extracted/DATA/$n$g.DAT" -Txt "script_ptbr/$n$g.txt" -Out "build_ptbr/files/DATA/$n$g.DAT" } }
python -I tools/saiyuki_grp.py build
python -I tools/saiyuki_patch.py "Saiyuki - Journey West (USA).bin" "build_ptbr/Saiyuki - Journey West (PT-BR).bin" build_ptbr/files
```

El último paso escribe los archivos en su sitio dentro del disco, recalcula EDC/ECC y crea el `.cue`.
Crea el parche en esta ruta, porque el port y el traductor lo usan:
```powershell
python -I tools/saiyuki_ppf.py make "<original>.bin" "build_ptbr/Saiyuki - Journey West (PT-BR).bin" "dist/patch/Saiyuki - Journey West (PT-BR).ppf"
```

## 3. Port para Windows

```powershell
python -I tools/saiyuki_hdfont.py build_ptbr/files/GRP/FONT.GRP SaiyukiRecomp/src/saiyuki_hdfont.h
$env:PSXRECOMP_TOOLCHAIN_DIR = "C:\llvm-mingw"
$env:PATH = "$env:PSXRECOMP_TOOLCHAIN_DIR\bin;$env:PATH"
python SaiyukiRecomp/psxrecomp/tools/title.py build --project-root SaiyukiRecomp --mode quick --disc "build_ptbr/Saiyuki - Journey West (PT-BR).cue"
```

- `saiyuki_hdfont.py` genera la fuente del "Texto en HD" con las fuentes Segoe UI Semibold y Bahnschrift de Windows.
- El modo `quick` usa OpenBIOS. El exe queda en `SaiyukiRecomp/build/quick/`; copia allí `libc++.dll` y `libunwind.dll` desde la carpeta `bin` de llvm-mingw.
- El modo `quick` configura una build **Debug**, lenta en los vídeos. Para jugar o publicar, pásala a Release: `cmake -DCMAKE_BUILD_TYPE=Release SaiyukiRecomp/build/quick`. `packaging/make_release.py` rechaza las builds que no sean Release.
- Después de la primera configuración, `cmake --build SaiyukiRecomp/build/quick` recompila solo lo que cambió.
- Para activar Vulkan, apunta `VULKAN_SDK` a un SDK de Vulkan antes de configurar.

## 4. Texturas en HD (opcional)

Las texturas HD salen del arte del juego, así que no están en el repositorio. Cada uno genera las suyas:

1. En el juego, activa F10 → Mods → Texturas en HD → **Capturar texturas** y recorre las zonas que quieras. Las capturas van a `hud_pack/dumps`.
2. HUD y retratos:
   ```powershell
   python -I tools/saiyuki_hudhd.py SaiyukiRecomp/mods/preloaded/packages/saiyuki.remaster/1.0.0/hud_pack
   ```
3. Escenario, con Real-ESRGAN:
   ```powershell
   $pack = "SaiyukiRecomp/mods/preloaded/packages/saiyuki.remaster/1.0.0/hud_pack"
   python -I tools/saiyuki_scenehd.py "$pack/replacements/scenery" "$pack/dumps" --exclude "$pack/replacements/hud" --alpha-list SaiyukiRecomp/hud_hd/scenery_alpha.txt --esrgan C:\realesrgan\realesrgan-ncnn-vulkan.exe --only-new
   ```

## 5. APK para Android

```bash
# Git Bash, dentro de SaiyukiRecomp/. Configuración inicial (una vez):
cmake -S . -B build/android -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29 -DSDL3_DIR=<sdl3-arm64>/lib/cmake/SDL3
cp -r build/quick/generated/bios build/android/generated/      # OpenBIOS del build de PC
cmake --build build/android
ANDROID_TOOLS=/c/android bash android/build_apk.sh            # -> android/out/SaiyukiRemaster.apk
```

- `ANDROID_TOOLS` contiene `sdk/`, `jdk-17/`, `SDL3-3.4.10/` (código) y `sdl3-arm64/` (SDL compilado).
- El APK se firma con una clave de depuración (`android/debug.keystore`), creada la primera vez.
- Instala por USB con `android/install_android.ps1`. Más detalles en [SaiyukiRecomp/android/README.md](../../SaiyukiRecomp/android/README.md) (en portugués).

## 6. Traductor (Windows y Android)

El traductor aplica el parche al disco original. Solo lleva el `.ppf`, nada del juego, por eso puede ir en la release.

```bash
# Git Bash, en la raíz del repositorio. Necesita el .ppf en dist/patch/ (paso 2).
TOOLCHAIN=/c/llvm-mingw sh tradutor/windows/build.sh          # -> tradutor/windows/out/Saiyuki-PTBR-Tradutor.exe
ANDROID_TOOLS=/c/android bash tradutor/android/build_apk.sh   # -> tradutor/android/out/Saiyuki-PTBR-Tradutor.apk
```

- El núcleo en C (`tradutor/core/sy_ptbr.c`) lee el disco una vez, aplica el PPF y comprueba el SHA-1 de la entrada y la salida. El exe de Windows y el remaster lo usan; Android usa la misma lógica en Java (`PtbrPatch.java`).
- El APK se firma con `tradutor/android/tradutor.keystore`, creada la primera vez. **Guarda esa clave**: las actualizaciones de la app la necesitan. Para usar otra, pasa `KEYSTORE=` y `KS_PASS=`.
- El remaster hace lo mismo solo: en PC, `src/saiyuki_disc.c` traduce el disco elegido en el launcher (CMake copia el `.ppf` a `assets/ptbr.ppf`); en Android, la `SetupActivity` pide el juego al abrirse por primera vez.
