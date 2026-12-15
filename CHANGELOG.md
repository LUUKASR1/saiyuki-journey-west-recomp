# Changelog

[🇧🇷 Português](#-português) · [🇺🇸 English](#-english) · [🇪🇸 Español](#-español)

---

## 🇧🇷 Português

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
