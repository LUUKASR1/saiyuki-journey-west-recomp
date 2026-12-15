# Guide — Saiyuki: Journey West PT-BR + Remaster

[🇧🇷 Português](../pt-BR/GUIA.md) · [🇺🇸 English](GUIDE.md) · [🇪🇸 Español](../es/GUIA.md) · [⬅ Back to README](../../README.md)

> No game data is included in the releases. You need your own **Saiyuki: Journey West (USA), SLUS-01381** disc, dumped to a `.bin` + `.cue`.
> The release ships only the translation patch. The PC executable and the APK contain the recompiled game code, so you build your own from your disc: see [BUILD.md](BUILD.md).
> The game text is translated to **Brazilian Portuguese**. The menus of the remaster (F10) can be switched to English or Spanish.

## Contents
1. [Apply the translation (PPF patch)](#1-apply-the-translation-ppf-patch)
2. [Windows](#2-windows)
3. [Android](#3-android)
4. [Controls](#4-controls)
5. [Game menu (F10)](#5-game-menu-f10)
6. [Remaster options (mods)](#6-remaster-options-mods)
7. [Saves](#7-saves)
8. [Troubleshooting](#8-troubleshooting)

## 1. Apply the translation (PPF patch)

Base disc: **a single `.bin`**, 522,226,320 bytes, SHA-1 `c945fb365b6e1407ce681d2fae64c6a29f4cb61c`.

- **PPF-O-Matic** or **[Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/):** pick the original `.bin` and `Saiyuki - Journey West (PT-BR).ppf`. The patch changes the file in place, so **keep a copy of the original**.
- **Python 3** (checks the SHA-1 before and after and writes the `.cue`):
  ```
  python saiyuki_ppf.py apply "Saiyuki - Journey West (USA).bin" "Saiyuki - Journey West (PT-BR).ppf" "Saiyuki - Journey West (PT-BR).bin"
  ```

Expected result: SHA-1 `dbd137e0c9c7c143c08abc1e68bc9b3ed9194647`.
The patched disc also works on PS1 emulators and on a console, burned to a CD.

## 2. Windows

1. Build the port following [BUILD.md](BUILD.md). The game folder is `SaiyukiRecomp/build/quick`, with the exe, `libc++.dll` and `libunwind.dll`.
2. Put the patched disc in a `disc` folder next to the exe, with these names:
   ```
   disc\Saiyuki - Journey West (PT-BR).bin
   disc\Saiyuki - Journey West (PT-BR).cue
   ```
3. Run `Saiyuki_-_Journey_West.exe`.

The executable contains the translated game code, so it **only works with the PT-BR disc**.
The free OpenBIOS is bundled. No Sony BIOS is needed.

## 3. Android

Requirements: Android 10 or newer, arm64, OpenGL ES 3.2.

1. Install the `SaiyukiRemaster.apk` you built in [BUILD.md](BUILD.md#5-android-apk), allowing unknown sources if asked. Open the app once so it creates its folders.
2. Copy the patched `.bin` and `.cue` to:
   ```
   Android/data/br.saiyuki.remaster/files/disc/
   ```
   The app uses the first `.cue` in that folder.
3. Open the app again.

**Touch controls:** without a physical controller, on-screen buttons appear: D-pad, △ ○ ✕ □, L1/L2/R1/R2, Select, Start and **MENU**, which opens the game menu. You can slide your finger between directions and between buttons. They hide by themselves when a Bluetooth/USB controller is connected, or on devices with built-in controls.
To force them, create `files/touch.txt` containing `on` (always) or `off` (never).

**Bring saves from the PC:** copy them to `files/import/`, keeping the folders (for example `import/saves/card1.mcd`). The app moves everything on start.

## 4. Controls

| PS1 | Keyboard | Xbox controller | PlayStation controller |
|---|---|---|---|
| D-pad | Arrow keys | D-pad / left stick | D-pad / left stick |
| ✕ confirm | X | A | ✕ |
| ○ back | S | B | ○ |
| □ | Z | X | □ |
| △ command menu (battle) | A | Y | △ |
| L1 / R1 / L2 / R2 | Q / W / E / R | LB / RB / LT / RT | L1 / R1 / L2 / R2 |
| Start / Select | Enter / Right Shift | Menu / View | Options / Share |
| Game menu | **F10** | View + L3 | Share + L3 |

Rebind keys in F10 → Controls, or in `input.ini` and `keybinds.ini`.

## 5. Game menu (F10)

Open it with **F10**, **Select + L3** on a controller, or the on-screen **MENU** button on Android. Use the D-pad to move, ✕ to confirm and ○ to go back.

- **Display, Audio, Graphics, Controls.**
- **System → Language:** Português (BR), English or Español. This changes the menus only; the game text stays in Portuguese. The choice is saved in `ui_language.txt`.
- **Mods:** turns the remaster options on and off.

## 6. Remaster options (mods)

| Option | What it does |
|---|---|
| Widescreen | 16:9 or 21:9, HUD at the screen edges |
| 60 FPS | 30 → 60 fps. Up to 120/144 Hz with render thread and present thread on and FXAA off |
| HD textures | Scenery (ground, rocks, wood, trees) upscaled 4x with AI and a redrawn HUD. Needs the OpenGL renderer. Don't combine it with another HD texture pack |
| HD text | Dialogue and menu letters redrawn at high resolution |
| Lighting | Soft light and glow, intensity 0–200%. OpenGL only |

Some options restart the game when the menu closes, so save first.

## 7. Saves

- **Memory card:** the `saves` folder on PC, `files/saves` on Android.
- **Savestates:** from the F10 menu, stored in `saves/openbios`.

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| The game asks for the disc | Check that the PT-BR `.bin` and `.cue` are in `disc` with the right names and that the SHA-1 is `dbd137e0…` |
| The exe closes at once (`0xC0000135`) | `libc++.dll` and `libunwind.dll` are missing next to the exe: copy them from llvm-mingw's `bin` |
| HD textures don't show | Use the OpenGL renderer. On Vulkan the pack loads but the original art stays |
| Text shows in English | The disc is not patched, or the patch was applied to a different `.bin` |

Found a translation error or a crash? [Open an issue](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/issues/new/choose) with a screenshot and where it happened.
