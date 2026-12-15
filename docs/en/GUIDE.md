# Guide — Saiyuki: Journey West PT-BR + Remaster

[🇧🇷 Português](../pt-BR/GUIA.md) · [🇺🇸 English](GUIDE.md) · [🇪🇸 Español](../es/GUIA.md) · [⬅ Back to README](../../README.md)

> No game data is included in the releases. You need your own **Saiyuki: Journey West (USA), SLUS-01381** disc, dumped to a `.bin` + `.cue`.
> The release ships the **remaster** (Windows zip and Android APK), the **translator** and the translation patch. The remaster is also on **[RecompLauncher](https://recomplauncher.com)**: pick your original disc and press Play. To build it yourself, see [BUILD.md](BUILD.md).
> The game text is translated to **Brazilian Portuguese**. The menus of the remaster (F10) can be switched to English or Spanish.

## Contents
1. [Translate the game](#1-translate-the-game)
2. [Windows](#2-windows)
3. [Android](#3-android)
4. [Controls](#4-controls)
5. [Game menu (F10)](#5-game-menu-f10)
6. [Remaster options (mods)](#6-remaster-options-mods)
7. [Saves](#7-saves)
8. [Troubleshooting](#8-troubleshooting)

## 1. Translate the game

The easiest way is the **translator**, which needs no other program. It only accepts the right disc: **a single `.bin`**, 522,226,320 bytes (about 498 MB), SHA-1 `c945fb365b6e1407ce681d2fae64c6a29f4cb61c`. The original is not changed.

### On PC (Windows)
1. Download **[Saiyuki-PTBR-Tradutor.exe](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/latest/download/Saiyuki-PTBR-Tradutor.exe)** and run it.
   - If Windows says "Windows protected your PC", click **More info** → **Run anyway**. The warning shows because the program has no paid signature.
2. Click **Choose the game…** and pick your disc's `.bin` (or `.cue`). You can also drag the file onto the window.
3. After a few seconds you see **Done!**. The translated disc, `Saiyuki - Journey West (PT-BR).bin` + `.cue`, is in the same folder as the original; **Open folder** shows it.

### On a phone (Android 5 or newer)
1. Download **[Saiyuki-PTBR-Tradutor.apk](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/latest/download/Saiyuki-PTBR-Tradutor.apk)** and install it, allowing installs from this source if asked.
2. Open **Saiyuki PT-BR**, tap **Choose the game** and pick the `.bin`. If the game came in a **`.zip`**, pick the `.zip` itself; `.7z` and `.rar` must be extracted first.
3. When **Done!** appears, the translated disc is in **`Download/Saiyuki PT-BR`**. In your PS1 emulator (DuckStation, ePSXe, RetroArch…), open the `.cue` from that folder.

### Classic way (PPF patch)
`Saiyuki-PTBR-patch.zip` contains the `.ppf`:
- **PPF-O-Matic** or **[Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/):** pick the original `.bin` and `Saiyuki - Journey West (PT-BR).ppf`. The patch changes the file in place, so **keep a copy of the original**.
- **Python 3** (checks the SHA-1 before and after and writes the `.cue`):
  ```
  python saiyuki_ppf.py apply "Saiyuki - Journey West (USA).bin" "Saiyuki - Journey West (PT-BR).ppf" "Saiyuki - Journey West (PT-BR).bin"
  ```

Expected result, whichever way: SHA-1 `dbd137e0c9c7c143c08abc1e68bc9b3ed9194647`.
The translated disc works on any PS1 emulator and on a console, burned to a CD.

## 2. Windows

1. Build the port following [BUILD.md](BUILD.md). The game folder is `SaiyukiRecomp/build/quick`, with the exe, `libc++.dll` and `libunwind.dll`.
2. Run `Saiyuki_-_Journey_West.exe`. In the launcher, pick the **original** (USA) disc: the first time, the game applies the translation itself, writes the PT-BR disc to the `disc` folder next to the exe and uses it from then on. If you already have the translated disc, you can pick it directly.

The executable contains the translated game code, so it **only runs with the PT-BR disc**; the launcher takes care of that.
The free OpenBIOS is bundled. No Sony BIOS is needed.

## 3. Android

Requirements: Android 10 or newer, arm64, OpenGL ES 3.2.

1. Install the `SaiyukiRemaster.apk` you built in [BUILD.md](BUILD.md#5-android-apk), allowing unknown sources if asked.
2. Open the app. The first time you see **First step: choose your game**: tap **Choose the game** and pick the original `.bin` (or a `.zip` with it).
3. The app applies the translation, keeps its own copy and opens the game. Next time it opens straight away; the original file can be deleted.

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
| "This file is not Saiyuki: Journey West (USA)" | The translator needs the big `.bin` (about 498 MB) of the US release. Other regions or multi-track dumps do not work |
| "Windows protected your PC" when opening the translator | Click **More info** → **Run anyway** |
| "Not enough space" | The translated disc takes about 500 MB: free some space and try again |
| The game asks for the disc | Check that the PT-BR `.bin` and `.cue` are in `disc` with the right names and that the SHA-1 is `dbd137e0…` |
| The exe closes at once (`0xC0000135`) | `libc++.dll` and `libunwind.dll` are missing next to the exe: copy them from llvm-mingw's `bin` |
| HD textures don't show | Use the OpenGL renderer. On Vulkan the pack loads but the original art stays |
| Text shows in English | The disc is not patched, or the patch was applied to a different `.bin` |

Found a translation error or a crash? [Open an issue](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/issues/new/choose) with a screenshot and where it happened.
