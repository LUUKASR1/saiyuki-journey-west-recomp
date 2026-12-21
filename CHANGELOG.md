# Changelog

[🇧🇷 Português](#-português) · [🇺🇸 English](#-english) · [🇪🇸 Español](#-español)

---

## 🇧🇷 Português

### [1.2.1] — 2026-12-20

**Remaster (Windows)**
- Corrigido: os vídeos rodavam lentos (uns 37 quadros/s) porque o exe da 1.2.0 saiu numa compilação de depuração. Agora a compilação é otimizada e os vídeos rodam a 60 quadros/s, sem falhas no som.
- O APK de Android não muda; só ganha o número da versão nova.

### [1.2.0] — 2026-12-15

**RecompLauncher**
- O remaster agora vem pronto na release: `Saiyuki-PTBR-Remaster-v1.2.0-Windows-x64.zip` e `…-android-arm64.apk`. Não precisa mais compilar.
- Suporte ao [RecompLauncher](https://recomplauncher.com): ele pede o disco original, aplica a tradução numa etapa com barra de progresso e abre o jogo direto no Jogar. Saves em `saves/`.
- Novo modo sem janela `--prepare-disc` no exe, usado por essa etapa.

### [1.1.0] — 2026-12-15

**Tradutor**
- Novo tradutor para **Windows** e **Android**: escolha o `.bin` do jogo e ele gera o disco em PT-BR, sem PPF-O-Matic nem outros programas. Aceita `.cue` no PC e `.zip` no celular, confere o disco antes e o resultado depois (SHA-1) e explica o que fazer quando o arquivo não serve.
- Janela no estilo do jogo, em português, inglês ou espanhol, conforme o idioma do sistema. Não leva nada do jogo, só o patch.

**Remaster**
- PC: no launcher, basta escolher o disco **original**. Na primeira vez, o jogo aplica a tradução sozinho e grava o disco PT-BR na pasta `disc`.
- Android: nova tela inicial que pede o jogo. O app traduz, guarda a própria cópia e abre o jogo; não é mais preciso copiar arquivos para `Android/data`.

### [1.0.0] — 2026-12-14

Primeira versão pública.

**Tradução PT-BR**
- Diálogos completos das duas versões do jogo (Sanzo homem e mulher), mais de 8.600 falas, com a concordância de gênero revisada.
- Menus, descrições, diário, missões e falas de loja do executável: 2.503 textos.
- Textos em imagem: "Batalha!", "Objetivo", os 33 objetivos, nomes de lugares, títulos de capítulo, menu do título, mapa-múndi, HUD de batalha, tela de resultado e minijogo de cartas.
- Fonte com 18 letras acentuadas e larguras ajustadas; quebra de linha conferida em todas as falas.
- Nomes de armas, itens, magias, golpes e técnicas mantidos como no original.
- Patch PPF 3.0 com conferência de SHA-1.

**Port nativo (PSXRecomp)**
- Jogo recompilado para C (3.859 funções), rodando sem emulador no Windows e no Android.
- OpenBIOS incluída: não é preciso BIOS da Sony.

**Remaster**
- Widescreen 16:9 e 21:9, com o HUD nas bordas.
- 60 fps, chegando a 120/144 Hz.
- Texturas em HD: 176 texturas do cenário ampliadas 4x com Real-ESRGAN e 29 peças do HUD redesenhadas.
- Texto em HD: fonte dos diálogos e do HUD redesenhada em escala 4x, com a paleta do jogo.
- Iluminação com intensidade de 0 a 200%.
- Menu do jogo (F10) com o tema das janelas do jogo, em português, inglês e espanhol, com troca de idioma na hora.
- Ícone com o retrato do Sanzo no exe, na janela e no app do Android (ícone adaptativo).

**Android**
- APK para arm64, Android 10+, com OpenGL ES 3.2 (~60 fps na batalha).
- Controle na tela de toque no estilo do jogo, com botão MENU. Some sozinho com um controle físico; `touch.txt` força.
- Importação de saves do PC.

**Correções**
- Texto em HD: a primeira letra de uma fala podia sair errada depois de carregar um savestate ("Oma" no lugar de "Uma").
- Android: a barra de navegação cobria a parte de baixo da tela com o controle de toque ativo.

---

## 🇺🇸 English

### [1.2.1] — 2026-12-20

**Remaster (Windows)**
- Fixed: the movies ran slow (about 37 fps) because the 1.2.0 exe was a debug build. It is now an optimized build, and the movies run at 60 fps with no audio dropouts.
- The Android APK is unchanged apart from the new version number.

### [1.2.0] — 2026-12-15

**RecompLauncher**
- The remaster now ships ready to play in the release: `Saiyuki-PTBR-Remaster-v1.2.0-Windows-x64.zip` and `…-android-arm64.apk`. No build needed.
- [RecompLauncher](https://recomplauncher.com) support: it asks for the original disc, applies the translation in a setup step with a progress bar and starts the game straight from Play. Saves in `saves/`.
- New windowless `--prepare-disc` mode in the exe, used by that step.

### [1.1.0] — 2026-12-15

**Translator**
- New translator for **Windows** and **Android**: pick the game's `.bin` and it builds the PT-BR disc, no PPF-O-Matic or other tools needed. It takes a `.cue` on PC and a `.zip` on phones, checks the disc before and the result after (SHA-1), and says what to do when the file is not the right one.
- Window styled after the game, in Portuguese, English or Spanish, following the system language. It carries only the patch, no game data.

**Remaster**
- PC: just pick the **original** disc in the launcher. The first time, the game applies the translation itself and writes the PT-BR disc to the `disc` folder.
- Android: new first screen that asks for the game. The app translates it, keeps its own copy and opens the game; no more copying files to `Android/data`.

### [1.0.0] — 2026-12-14

First public release.

**Brazilian Portuguese translation**
- Full dialogue for both versions of the game (male and female Sanzo), over 8,600 lines, with gender agreement reviewed.
- Executable menus, descriptions, diary, missions and shop lines: 2,503 strings.
- In-image text: "Battle!", "Objective", all 33 objectives, place names, chapter titles, title menu, world map, battle HUD, results screen and card minigame.
- Font with 18 accented letters and adjusted widths; line wrapping checked for every line.
- Weapon, item, spell, move and technique names kept as in the original.
- PPF 3.0 patch with SHA-1 verification.

**Native port (PSXRecomp)**
- Game recompiled to C (3,859 functions), running without an emulator on Windows and Android.
- OpenBIOS bundled: no Sony BIOS needed.

**Remaster**
- 16:9 and 21:9 widescreen with the HUD at the screen edges.
- 60 fps, up to 120/144 Hz.
- HD textures: 176 scenery textures upscaled 4x with Real-ESRGAN and 29 redrawn HUD pieces.
- HD text: dialogue and HUD font redrawn at 4x, using the game's palette.
- Lighting with 0–200% intensity.
- In-game menu (F10) themed after the game's windows, in Portuguese, English and Spanish, switchable at runtime.
- Sanzo portrait icon for the exe, the window and the Android app (adaptive icon).

**Android**
- arm64 APK for Android 10+, OpenGL ES 3.2 (~60 fps in battle).
- Game-styled touch controls with a MENU button. They hide when a physical controller is present; `touch.txt` forces them.
- Memory card saves can be imported from the PC.

**Fixes**
- HD text: the first letter of a line could be wrong after loading a savestate.
- Android: the navigation bar covered the bottom of the screen while touch controls were active.

---

## 🇪🇸 Español

### [1.2.1] — 2026-12-20

**Remaster (Windows)**
- Corregido: los vídeos iban lentos (unos 37 fps) porque el exe de la 1.2.0 salió en una compilación de depuración. Ahora la compilación está optimizada y los vídeos van a 60 fps, sin cortes de sonido.
- El APK de Android no cambia, solo lleva el número de la nueva versión.

### [1.2.0] — 2026-12-15

**RecompLauncher**
- El remaster ahora viene listo en la release: `Saiyuki-PTBR-Remaster-v1.2.0-Windows-x64.zip` y `…-android-arm64.apk`. Ya no hace falta compilar.
- Soporte para [RecompLauncher](https://recomplauncher.com): pide el disco original, aplica la traducción en un paso con barra de progreso y abre el juego directo con Jugar. Partidas en `saves/`.
- Nuevo modo sin ventana `--prepare-disc` en el exe, usado por ese paso.

### [1.1.0] — 2026-12-15

**Traductor**
- Nuevo traductor para **Windows** y **Android**: elige el `.bin` del juego y genera el disco en PT-BR, sin PPF-O-Matic ni otros programas. Acepta `.cue` en PC y `.zip` en el móvil, comprueba el disco antes y el resultado después (SHA-1) y explica qué hacer cuando el archivo no sirve.
- Ventana con el estilo del juego, en portugués, inglés o español según el idioma del sistema. Solo lleva el parche, nada del juego.

**Remaster**
- PC: basta con elegir el disco **original** en el launcher. La primera vez, el juego aplica la traducción solo y guarda el disco PT-BR en la carpeta `disc`.
- Android: nueva pantalla inicial que pide el juego. La app lo traduce, guarda su propia copia y abre el juego; ya no hace falta copiar archivos a `Android/data`.

### [1.0.0] — 2026-12-14

Primera versión pública.

**Traducción al portugués de Brasil**
- Diálogos completos de las dos versiones del juego (Sanzo hombre y mujer), más de 8.600 líneas, con la concordancia de género revisada.
- Menús, descripciones, diario, misiones y frases de tienda del ejecutable: 2.503 textos.
- Textos en imagen: "¡Batalla!", "Objetivo", los 33 objetivos, nombres de lugares, títulos de capítulo, menú del título, mapa del mundo, HUD de batalla, pantalla de resultados y minijuego de cartas.
- Fuente con 18 letras acentuadas y anchos ajustados; salto de línea revisado en todas las líneas.
- Nombres de armas, objetos, magias, golpes y técnicas como en el original.
- Parche PPF 3.0 con verificación SHA-1.

**Port nativo (PSXRecomp)**
- Juego recompilado a C (3.859 funciones), sin emulador, en Windows y Android.
- OpenBIOS incluida: no hace falta la BIOS de Sony.

**Remaster**
- Panorámico 16:9 y 21:9 con el HUD en los bordes.
- 60 fps, hasta 120/144 Hz.
- Texturas en HD: 176 texturas del escenario ampliadas 4x con Real-ESRGAN y 29 piezas del HUD redibujadas.
- Texto en HD: fuente de diálogos y HUD redibujada a 4x con la paleta del juego.
- Iluminación con intensidad de 0 a 200%.
- Menú del juego (F10) con el estilo de las ventanas del juego, en portugués, inglés y español, cambiable al momento.
- Icono con el retrato de Sanzo en el exe, la ventana y la app de Android (icono adaptativo).

**Android**
- APK arm64 para Android 10+, OpenGL ES 3.2 (~60 fps en batalla).
- Controles táctiles con el estilo del juego y botón MENU. Se ocultan con un mando físico; `touch.txt` los fuerza.
- Importación de partidas del PC.

**Correcciones**
- Texto en HD: la primera letra de una línea podía salir mal después de cargar un savestate.
- Android: la barra de navegación tapaba la parte inferior de la pantalla con los controles táctiles activos.

[1.0.0]: https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/tag/v1.0.0
