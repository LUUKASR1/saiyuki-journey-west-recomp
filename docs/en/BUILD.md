# Building — translation, PC port and APK

[🇧🇷 Português](../pt-BR/COMPILAR.md) · [🇺🇸 English](BUILD.md) · [🇪🇸 Español](../es/COMPILAR.md) · [⬅ Back to README](../../README.md)

This guide builds everything from scratch. To just play, use the [releases](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases) and the [guide](GUIDE.md).
Game formats (text, font, graphics, pointers) are documented in Portuguese in [TECNICO.md](../TECNICO.md).

## Requirements

| For | You need |
|---|---|
| Everything | Git, Python 3.12 with Pillow (`pip install pillow`), and the **Saiyuki - Journey West (USA).bin** disc (SHA-1 `c945fb36…`) |
| Text | Windows PowerShell 5.1 (`tools/saiyuki_text.ps1`) |
| PC | CMake 3.20+, Ninja, [llvm-mingw](https://github.com/mstorsjo/llvm-mingw) (clang 22, UCRT) |
| Android | Android SDK with NDK r28c, platform android-35, build-tools 35.0.1; JDK 17; SDL 3.4.10 built for arm64 |
| HD scenery (optional) | [Real-ESRGAN ncnn-vulkan](https://github.com/xinntao/Real-ESRGAN/releases) |

## 1. Clone

```powershell
git clone --recursive https://github.com/LUUKASR1/saiyuki-journey-west-recomp.git
cd saiyuki-journey-west-recomp
powershell -ExecutionPolicy Bypass -File SaiyukiRecomp\patches\apply.ps1
```

`apply.ps1` applies the remaster's changes to the `psxrecomp` and `recomp-ui` submodules, such as HD textures and text, touch controls and the trilingual menus. On Linux or Git Bash, use `sh SaiyukiRecomp/patches/apply.sh`.

## 2. Build the PT-BR disc

Put the original `.bin` in the repository root and run, in order:

```powershell
python -I tools/saiyuki_iso.py "Saiyuki - Journey West (USA).bin" extract extracted
python -I tools/saiyuki_ptbr_font.py extracted/GRP/FONT.GRP extracted/SLUS_013.81 build_ptbr/files
python -I tools/saiyuki_exetext.py insert
foreach ($n in 'ABEVENT','MSEVENT','BBEVENT','MBEVENT','EBEVENT') { foreach ($g in 'M','F') {
  tools/saiyuki_text.ps1 -Mode insert -File "extracted/DATA/$n$g.DAT" -Txt "script_ptbr/$n$g.txt" -Out "build_ptbr/files/DATA/$n$g.DAT" } }
python -I tools/saiyuki_grp.py build
python -I tools/saiyuki_patch.py "Saiyuki - Journey West (USA).bin" "build_ptbr/Saiyuki - Journey West (PT-BR).bin" build_ptbr/files
```

The last step writes the files in place on the disc, recomputes EDC/ECC and writes the `.cue`.
Make the patch at this path, because the port and the translator use it:
```powershell
python -I tools/saiyuki_ppf.py make "<original>.bin" "build_ptbr/Saiyuki - Journey West (PT-BR).bin" "dist/patch/Saiyuki - Journey West (PT-BR).ppf"
```

## 3. Windows port

```powershell
python -I tools/saiyuki_hdfont.py build_ptbr/files/GRP/FONT.GRP SaiyukiRecomp/src/saiyuki_hdfont.h
$env:PSXRECOMP_TOOLCHAIN_DIR = "C:\llvm-mingw"
$env:PATH = "$env:PSXRECOMP_TOOLCHAIN_DIR\bin;$env:PATH"
python SaiyukiRecomp/psxrecomp/tools/title.py build --project-root SaiyukiRecomp --mode quick --disc "build_ptbr/Saiyuki - Journey West (PT-BR).cue"
```

- `saiyuki_hdfont.py` builds the "HD text" font from the Windows fonts Segoe UI Semibold and Bahnschrift.
- `quick` mode uses OpenBIOS. The exe lands in `SaiyukiRecomp/build/quick/`; copy `libc++.dll` and `libunwind.dll` there from llvm-mingw's `bin`.
- `quick` mode configures a **Debug** build, which is slow in the movies. To play or publish, switch to Release: `cmake -DCMAKE_BUILD_TYPE=Release SaiyukiRecomp/build/quick`. `packaging/make_release.py` refuses builds that are not Release.
- After the first configure, `cmake --build SaiyukiRecomp/build/quick` rebuilds only what changed.
- To enable Vulkan, point `VULKAN_SDK` at a Vulkan SDK before configuring.

## 4. HD textures (optional)

HD textures are derived from the game's art, so they are not in the repository. Generate your own:

1. In game, turn on F10 → Mods → HD textures → **Capture textures** and play through the areas you want. Dumps go to `hud_pack/dumps`.
2. HUD and portraits:
   ```powershell
   python -I tools/saiyuki_hudhd.py SaiyukiRecomp/mods/preloaded/packages/saiyuki.remaster/1.0.0/hud_pack
   ```
3. Scenery, with Real-ESRGAN:
   ```powershell
   $pack = "SaiyukiRecomp/mods/preloaded/packages/saiyuki.remaster/1.0.0/hud_pack"
   python -I tools/saiyuki_scenehd.py "$pack/replacements/scenery" "$pack/dumps" --exclude "$pack/replacements/hud" --alpha-list SaiyukiRecomp/hud_hd/scenery_alpha.txt --esrgan C:\realesrgan\realesrgan-ncnn-vulkan.exe --only-new
   ```

## 5. Android APK

```bash
# Git Bash, inside SaiyukiRecomp/. First configure (once):
cmake -S . -B build/android -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-29 -DSDL3_DIR=<sdl3-arm64>/lib/cmake/SDL3
cp -r build/quick/generated/bios build/android/generated/      # OpenBIOS from the PC build
cmake --build build/android
ANDROID_TOOLS=/c/android bash android/build_apk.sh            # -> android/out/SaiyukiRemaster.apk
```

- `ANDROID_TOOLS` holds `sdk/`, `jdk-17/`, `SDL3-3.4.10/` (source) and `sdl3-arm64/` (built SDL).
- The APK is signed with a debug key (`android/debug.keystore`), created on first run.
- Install over USB with `android/install_android.ps1`. More in [SaiyukiRecomp/android/README.md](../../SaiyukiRecomp/android/README.md) (Portuguese).

## 6. Translator (Windows and Android)

The translator applies the patch to the original disc. It carries only the `.ppf`, no game data, so it can go in the release.

```bash
# Git Bash, at the repository root. Needs the .ppf in dist/patch/ (step 2).
TOOLCHAIN=/c/llvm-mingw sh tradutor/windows/build.sh          # -> tradutor/windows/out/Saiyuki-PTBR-Tradutor.exe
ANDROID_TOOLS=/c/android bash tradutor/android/build_apk.sh   # -> tradutor/android/out/Saiyuki-PTBR-Tradutor.apk
```

- The C core (`tradutor/core/sy_ptbr.c`) reads the disc once, applies the PPF and checks the SHA-1 of input and output. The Windows exe and the remaster use it; Android uses the same logic in Java (`PtbrPatch.java`).
- The APK is signed with `tradutor/android/tradutor.keystore`, created on first build. **Keep that key**: app updates need it. To use another one, pass `KEYSTORE=` and `KS_PASS=`.
- The remaster does the same by itself: on PC, `src/saiyuki_disc.c` translates the disc picked in the launcher (CMake copies the `.ppf` to `assets/ptbr.ppf`); on Android, `SetupActivity` asks for the game on first start.
