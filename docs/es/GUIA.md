# Guía — Saiyuki: Journey West PT-BR + Remaster

[🇧🇷 Português](../pt-BR/GUIA.md) · [🇺🇸 English](../en/GUIDE.md) · [🇪🇸 Español](GUIA.md) · [⬅ Volver al README](../../README.md)

> Las releases no incluyen nada del juego. Necesitas tu propio disco **Saiyuki: Journey West (USA), SLUS-01381**, copiado a un `.bin` + `.cue`.
> La release trae el **remaster** (zip de Windows y APK de Android), el **traductor** y el parche de la traducción. El remaster también está en **[RecompLauncher](https://recomplauncher.com)**: elige tu disco original y pulsa Jugar. Para compilarlo tú mismo, mira [COMPILAR.md](COMPILAR.md).
> El texto del juego está traducido al **portugués de Brasil**. Los menús del remaster (F10) pueden estar en español o inglés.

## Índice
1. [Traducir el juego](#1-traducir-el-juego)
2. [Windows](#2-windows)
3. [Android](#3-android)
4. [Controles](#4-controles)
5. [Menú del juego (F10)](#5-menú-del-juego-f10)
6. [Opciones del remaster (mods)](#6-opciones-del-remaster-mods)
7. [Partidas guardadas](#7-partidas-guardadas)
8. [Problemas comunes](#8-problemas-comunes)

## 1. Traducir el juego

Lo más fácil es el **traductor**, que no necesita ningún otro programa. Solo acepta el disco correcto: **un único `.bin`** de 522.226.320 bytes (unos 498 MB), SHA-1 `c945fb365b6e1407ce681d2fae64c6a29f4cb61c`. El original no se modifica.

### En PC (Windows)
1. Descarga **[Saiyuki-PTBR-Tradutor.exe](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/latest/download/Saiyuki-PTBR-Tradutor.exe)** y ábrelo.
   - Si Windows dice "Windows protegió tu PC", haz clic en **Más información** → **Ejecutar de todas formas**. El aviso sale porque el programa no tiene firma de pago.
2. Haz clic en **Elegir el juego…** y elige el `.bin` (o el `.cue`) de tu disco. También puedes arrastrar el archivo a la ventana.
3. En unos segundos aparece **¡Listo!**. El disco traducido, `Saiyuki - Journey West (PT-BR).bin` + `.cue`, queda en la misma carpeta que el original; **Abrir carpeta** lo muestra.

### En el móvil (Android 5 o superior)
1. Descarga **[Saiyuki-PTBR-Tradutor.apk](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/latest/download/Saiyuki-PTBR-Tradutor.apk)** e instálalo; si lo pide, permite instalar apps de esta fuente.
2. Abre **Saiyuki PT-BR**, toca **Elegir el juego** y elige el `.bin`. Si el juego vino en un **`.zip`**, elige el `.zip` directamente; los `.7z` y `.rar` hay que extraerlos antes.
3. Cuando aparezca **¡Listo!**, el disco traducido está en **`Download/Saiyuki PT-BR`**. En tu emulador de PS1 (DuckStation, ePSXe, RetroArch…), abre el `.cue` de esa carpeta.

### Método clásico (parche PPF)
`Saiyuki-PTBR-patch.zip` trae el `.ppf`:
- **PPF-O-Matic** o **[Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/):** elige el `.bin` original y `Saiyuki - Journey West (PT-BR).ppf`. El parche modifica el propio archivo, así que **guarda una copia del original**.
- **Python 3** (comprueba el SHA-1 antes y después y crea el `.cue`):
  ```
  python saiyuki_ppf.py apply "Saiyuki - Journey West (USA).bin" "Saiyuki - Journey West (PT-BR).ppf" "Saiyuki - Journey West (PT-BR).bin"
  ```

Resultado esperado, por cualquier camino: SHA-1 `dbd137e0c9c7c143c08abc1e68bc9b3ed9194647`.
El disco traducido funciona en cualquier emulador de PS1 y en la consola, grabado en CD.

## 2. Windows

1. Compila el port siguiendo [COMPILAR.md](COMPILAR.md). La carpeta del juego es `SaiyukiRecomp/build/quick`, con el exe, `libc++.dll` y `libunwind.dll`.
2. Abre `Saiyuki_-_Journey_West.exe`. En el launcher, elige el disco **original** (USA): la primera vez el juego aplica la traducción solo, guarda el disco PT-BR en la carpeta `disc`, junto al exe, y lo usa desde entonces. Si ya tienes el disco traducido, puedes elegirlo directamente.

El ejecutable ya trae el código del juego traducido, por eso **solo funciona con el disco PT-BR**; el launcher se encarga de eso.
Ya incluye la BIOS libre (OpenBIOS). No hace falta la BIOS de Sony.

## 3. Android

Requisitos: Android 10 o superior, procesador arm64 y OpenGL ES 3.2.

1. Instala el `SaiyukiRemaster.apk` que generaste en [COMPILAR.md](COMPILAR.md#5-apk-para-android); si lo pide, permite fuentes desconocidas.
2. Abre la app. La primera vez aparece **Primer paso: elige tu juego**: toca **Elegir el juego** y elige el `.bin` original (o un `.zip` con él).
3. La app aplica la traducción, guarda su propia copia y abre el juego. Las siguientes veces abre directamente; puedes borrar el archivo original.

**Controles táctiles:** sin mando físico aparecen botones en la pantalla: cruceta, △ ○ ✕ □, L1/L2/R1/R2, Select, Start y **MENU**, que abre el menú del juego. Puedes deslizar el dedo entre direcciones y entre botones. Se ocultan solos al conectar un mando Bluetooth/USB o en equipos con controles integrados.
Para forzarlos, crea `files/touch.txt` con `on` (siempre) u `off` (nunca).

**Traer partidas del PC:** cópialas a `files/import/` manteniendo las carpetas (por ejemplo `import/saves/card1.mcd`). La app mueve todo al abrirse.

## 4. Controles

| PS1 | Teclado | Mando Xbox | Mando PlayStation |
|---|---|---|---|
| Cruceta | Flechas | Cruceta / stick izquierdo | Cruceta / stick izquierdo |
| ✕ confirmar | X | A | ✕ |
| ○ volver | S | B | ○ |
| □ | Z | X | □ |
| △ menú de comandos (batalla) | A | Y | △ |
| L1 / R1 / L2 / R2 | Q / W / E / R | LB / RB / LT / RT | L1 / R1 / L2 / R2 |
| Start / Select | Enter / Shift derecho | Menú / Vista | Options / Share |
| Menú del juego | **F10** | Vista + L3 | Share + L3 |

Cambia las teclas en F10 → Controles, o en `input.ini` y `keybinds.ini`.

## 5. Menú del juego (F10)

Ábrelo con **F10**, **Select + L3** en el mando o el botón **MENU** en Android. Muévete con la cruceta, confirma con ✕ y vuelve con ○.

- **Pantalla, Audio, Gráficos, Controles.**
- **Sistema → Idioma:** Português (BR), English o Español. Cambia solo los menús; el texto del juego sigue en portugués. La elección se guarda en `ui_language.txt`.
- **Mods:** activa y desactiva las opciones del remaster.

## 6. Opciones del remaster (mods)

| Opción | Qué hace |
|---|---|
| Panorámico | 16:9 o 21:9, HUD en los bordes |
| 60 FPS | De 30 a 60 fps. Hasta 120/144 Hz con render thread y present thread activos y sin FXAA |
| Texturas en HD | Escenario (suelo, rocas, madera, árboles) ampliado 4x con IA y HUD redibujado. Necesita el renderizador OpenGL. No lo combines con otro paquete de texturas HD |
| Texto en HD | Letras de diálogos y menús redibujadas en alta resolución |
| Iluminación | Luz y brillo suaves, intensidad de 0 a 200%. Solo OpenGL |

Algunas opciones reinician el juego al cerrar el menú; guarda antes.

## 7. Partidas guardadas

- **Memory card:** carpeta `saves` en PC, `files/saves` en Android.
- **Savestates:** desde el menú F10, en `saves/openbios`.

## 8. Problemas comunes

| Problema | Solución |
|---|---|
| "Este archivo no es Saiyuki: Journey West (USA)" | El traductor necesita el `.bin` grande (unos 498 MB) de la versión americana. Otras regiones o volcados con varias pistas no sirven |
| "Windows protegió tu PC" al abrir el traductor | Haz clic en **Más información** → **Ejecutar de todas formas** |
| "Falta espacio" | El disco traducido ocupa unos 500 MB: libera espacio y vuelve a intentarlo |
| El juego pide el disco | Revisa que el `.bin` y el `.cue` PT-BR estén en `disc` con los nombres correctos y que el SHA-1 sea `dbd137e0…` |
| El exe se cierra al instante (`0xC0000135`) | Faltan `libc++.dll` y `libunwind.dll` junto al exe: cópialas de la carpeta `bin` de llvm-mingw |
| No se ven las texturas HD | Usa el renderizador OpenGL. En Vulkan el paquete se carga, pero queda el arte original |
| El texto sale en inglés | El disco no está parcheado o el parche se aplicó a otro `.bin` |

¿Encontraste un error de traducción o un cierre? [Abre una issue](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/issues/new/choose) con una captura y el lugar donde ocurrió.
