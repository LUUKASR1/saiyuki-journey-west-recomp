<p align="center">
  <img alt="Saiyuki: Journey West — Tradução PT-BR e Remaster" src="docs/images/banner.jpg" width="820">
</p>

<h1 align="center">Saiyuki: Journey West — PT-BR + Remaster</h1>

<p align="center">
  <b>Tradução completa para português e port nativo (recompilação estática do PS1) para Windows e Android</b><br>
  <a href="#-português">🇧🇷 Português</a> · <a href="#-english">🇺🇸 English</a> · <a href="#-español">🇪🇸 Español</a>
</p>

<p align="center">
  <a href="https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/latest"><img alt="Versão" src="https://img.shields.io/github/v/release/LUUKASR1/saiyuki-journey-west-recomp?style=for-the-badge&label=vers%C3%A3o&color=c9a24a"></a>
  <img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-0e1534?style=for-the-badge&logo=windows">
  <img alt="Android ARM64" src="https://img.shields.io/badge/Android-ARM64-0e1534?style=for-the-badge&logo=android">
  <br>
  <img alt="SLUS-01381" src="https://img.shields.io/badge/disco-SLUS--01381%20(USA)-5a4718?style=flat-square">
  <img alt="Jogo em PT-BR" src="https://img.shields.io/badge/jogo-PT--BR-5a4718?style=flat-square">
  <img alt="Menus PT EN ES" src="https://img.shields.io/badge/menus-PT%20%7C%20EN%20%7C%20ES-5a4718?style=flat-square">
  <a href="https://github.com/LUUKASR1/saiyuki-journey-west-recomp/issues"><img alt="Ajuda bem-vinda" src="https://img.shields.io/badge/ajuda-bem--vinda-2e2712?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/latest"><b>📥 Baixar o patch</b></a> ·
  <a href="#galeria"><b>🖼️ Galeria</b></a> ·
  <a href="CHANGELOG.md"><b>📝 Mudanças</b></a> ·
  <a href="https://github.com/LUUKASR1/saiyuki-journey-west-recomp/issues/new/choose"><b>🐞 Reportar um problema</b></a>
</p>

---

## 🇧🇷 Português

> **Projeto de fã, sem fins lucrativos.**<br>
> **Nenhum arquivo do jogo está aqui nem nas releases.** Você precisa do seu próprio disco *Saiyuki: Journey West* (USA, SLUS-01381). A release traz o **patch da tradução**. O executável do PC e o APK contêm o código do jogo recompilado, então cada um gera o seu a partir do próprio disco. A BIOS livre OpenBIOS já vem incluída; não é preciso BIOS da Sony.

### ✨ Destaques
- 🗣️ **Tradução completa para PT-BR:** diálogos das versões com Sanzo homem e mulher, menus, descrições, diário, missões e textos em imagem (títulos, "Objetivo", mapa, HUD). Ganhou acentos na fonte original. Nomes de armas, itens, magias e golpes ficam como no original.
- 🖥️ **Port nativo:** o código do PS1 foi recompilado para C com o [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp). Roda como programa do Windows e app de Android, sem emulador.
- 🖼️ **Widescreen 16:9 ou 21:9**, com o HUD nas bordas da tela.
- 🎨 **Texturas em HD:** cenário (chão, pedra, madeira, árvores) ampliado 4x com IA e HUD de batalha redesenhado.
- 🔤 **Texto em HD:** as letras dos diálogos e menus são redesenhadas em alta resolução.
- 🎞️ **60 fps** (até 120/144 Hz), **iluminação** opcional e resolução interna de 4x (ajustável).
- 🎛️ **Menu do jogo (F10)** no estilo das janelas do jogo, em **português, inglês e espanhol**.
- 📱 **Android** com controle na tela de toque, que some sozinho quando há um controle físico.

### 🎮 Compatibilidade

| Disco | Windows | Android | Console / emulador |
|---|:---:|:---:|:---:|
| Saiyuki: Journey West (USA) — SLUS-01381 | ✅ | ✅ | ✅ só a tradução (patch PPF) |

✅ funciona · Outras regiões e versões não são suportadas.

### 📥 Instalação rápida

<table>
<tr><th>💿 Tradução (emulador ou console)</th><th>🪟 Windows / 🤖 Android (remaster)</th></tr>
<tr valign="top"><td>

1. Baixe `Saiyuki-PTBR-patch.zip` nas [releases](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/latest).
2. Aplique o `.ppf` no `.bin` original com PPF-O-Matic ou Rom Patcher JS.
3. Jogue no emulador de PS1 que preferir ou grave o disco.

</td><td>

1. Aplique o patch para ter o disco em PT-BR.
2. Compile o port com o seu disco, seguindo [COMPILAR.md](docs/pt-BR/COMPILAR.md).
3. No PC, abra `Saiyuki_-_Journey_West.exe`. No Android, instale o APK e copie o disco para `Android/data/br.saiyuki.remaster/files/disc/`.

</td></tr>
</table>

📖 Passo a passo, controles e opções: **[Guia completo](docs/pt-BR/GUIA.md)** · Para compilar: **[docs/pt-BR/COMPILAR.md](docs/pt-BR/COMPILAR.md)**

<a id="galeria"></a>

### 🖼️ Galeria

<table>
<tr>
<td align="center"><img src="docs/images/pc-battle.jpg" width="300"><br><sub>Batalha em 16:9 com HUD em HD</sub></td>
<td align="center"><img src="docs/images/pc-temple.jpg" width="300"><br><sub>Diálogo em português com texto em HD</sub></td>
<td align="center"><img src="docs/images/pc-stone.jpg" width="300"><br><sub>Prólogo</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/images/pc-forest.jpg" width="300"><br><sub>Primeira batalha</sub></td>
<td align="center"><img src="docs/images/android-touch-battle.jpg" width="300"><br><sub>Android com controle de toque</sub></td>
<td align="center"><img src="docs/images/android-menu.jpg" width="300"><br><sub>Menu do jogo, com escolha de idioma</sub></td>
</tr>
</table>

<p align="center"><img src="docs/images/compare-widescreen.jpg" width="900"><br><sub>PS1 original (4:3) × remaster (16:9 com texturas e texto em HD)</sub></p>
<p align="center"><img src="docs/images/compare-hd.jpg" width="900"><br><sub>Texturas originais × texturas em HD</sub></p>

### 🧩 Recursos por plataforma

| Recurso | Windows | Android |
|---|:---:|:---:|
| Tradução PT-BR | ✅ | ✅ |
| Widescreen 16:9 / 21:9 | ✅ | ✅ |
| 60 fps | ✅ (até 144 Hz) | ✅ |
| Texturas e texto em HD | ✅ (OpenGL) | ✅ (OpenGL ES) |
| Iluminação | ✅ (OpenGL) | ✅ (OpenGL ES) |
| Menu F10 em PT/EN/ES | ✅ | ✅ |
| Controle | Teclado, Xbox, PlayStation | Toque, Bluetooth, USB, controle embutido |
| Saves do cartão de memória | ✅ | ✅ (importa os do PC) |

### 🗂️ Organização do repositório

| Pasta | Conteúdo |
|---|---|
| `script_ptbr/` | A tradução: roteiros dos eventos, textos do executável e dos gráficos |
| `tools/` | Ferramentas em Python e PowerShell: texto, fonte, gráficos, injeção no disco, patch PPF, texturas HD |
| `SaiyukiRecomp/` | O port nativo: projeto do PSXRecomp, código do remaster, mods, Android |
| `SaiyukiRecomp/patches/` | Nossas mudanças nos motores `psxrecomp` e `recomp-ui` (submódulos) |
| `docs/` | Guias, notas técnicas e imagens |

### 🤝 Como ajudar
- Jogue e **[reporte](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/issues/new/choose)** erros de texto, frases cortadas ou travamentos. Mande um print e diga onde estava.
- Capture texturas de áreas novas (F10 → Mods → Texturas em HD → Capturar texturas) para ampliar o cenário HD.
- Teste o Android em celulares diferentes.

### ℹ️ Sobre
Saiyuki: Journey West foi lançado pela Koei em 2001 para PlayStation e nunca saiu em português. Este projeto traduz o jogo e o leva para PC e Android como programa nativo. O código do PS1 é recompilado para C, com melhorias que o console não permitia.

---

## 🇺🇸 English

> **Non-commercial fan project.**<br>
> **No game files are included here or in the releases.** You need your own *Saiyuki: Journey West* disc (USA, SLUS-01381). The release ships the **translation patch**. The PC executable and the APK contain the recompiled game code, so you build your own from your disc. The free OpenBIOS is bundled, so no Sony BIOS is needed.

### ✨ Highlights
- 🗣️ **Full Brazilian Portuguese translation** of dialogue (male and female Sanzo), menus, descriptions, diary, missions and in-image text, with accents added to the original font. Weapon, item, spell and move names stay as in the original.
- 🖥️ **Native port:** the PS1 code is statically recompiled to C with [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp). It runs as a Windows program and an Android app, with no emulator.
- 🖼️ **16:9 or 21:9 widescreen**, with the HUD at the screen edges.
- 🎨 **HD textures:** scenery upscaled 4x with AI and a redrawn battle HUD.
- 🔤 **HD text:** dialogue and menu letters redrawn at high resolution.
- 🎞️ **60 fps** (up to 120/144 Hz), optional **lighting**, and 4x internal resolution (adjustable).
- 🎛️ **In-game menu (F10)** styled after the game's windows, in **Portuguese, English and Spanish**.
- 📱 **Android** with on-screen touch controls that hide when a physical controller is present.

### 🎮 Compatibility

| Disc | Windows | Android | Console / emulator |
|---|:---:|:---:|:---:|
| Saiyuki: Journey West (USA) — SLUS-01381 | ✅ | ✅ | ✅ translation only (PPF patch) |

### 📥 Quick start
- **Translation (emulator or console):** download `Saiyuki-PTBR-patch.zip` from the [releases](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/latest), apply the `.ppf` with PPF-O-Matic or Rom Patcher JS, and play on any PS1 emulator or a burned disc.
- **Windows / Android (remaster):** patch your disc, then build the port with it by following [BUILD.md](docs/en/BUILD.md). On Android, copy the patched disc to `Android/data/br.saiyuki.remaster/files/disc/`.

📖 Full guide: **[docs/en/GUIDE.md](docs/en/GUIDE.md)** · Building: **[docs/en/BUILD.md](docs/en/BUILD.md)** · Screenshots: **[Gallery](#galeria)**

### 🧩 Features by platform
Windows and Android share every feature: translation, widescreen, 60 fps, HD textures and text, lighting, and the trilingual F10 menu. HD textures and lighting need the OpenGL renderer (OpenGL ES on Android). Android adds touch controls and imports memory card saves from the PC.

### 🤝 Help
Play and **[report](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/issues/new/choose)** text errors, cut-off lines or crashes, with a screenshot and where it happened. You can also capture textures from new areas for the HD scenery, or test the APK on other phones.

---

## 🇪🇸 Español

> **Proyecto de fans, sin fines de lucro.**<br>
> **No se incluye ningún archivo del juego aquí ni en las releases.** Necesitas tu propio disco de *Saiyuki: Journey West* (USA, SLUS-01381). La release trae el **parche de la traducción**. El ejecutable de PC y el APK contienen el código del juego recompilado, así que cada uno genera el suyo con su disco. Ya viene la BIOS libre OpenBIOS; no hace falta la BIOS de Sony.

### ✨ Destacados
- 🗣️ **Traducción completa al portugués de Brasil:** diálogos, menús, descripciones, diario, misiones y textos en imagen. Los nombres de armas, objetos, magias y golpes quedan como en el original.
- 🖥️ **Port nativo:** el código de PS1 se recompila a C con [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp). Funciona como programa de Windows y app de Android, sin emulador.
- 🖼️ **Pantalla panorámica 16:9 o 21:9**, con el HUD en los bordes.
- 🎨 **Texturas en HD:** escenario ampliado 4x con IA y HUD de batalla redibujado.
- 🔤 **Texto en HD**, **60 fps** (hasta 120/144 Hz), **iluminación** opcional y resolución interna de 4x (ajustable).
- 🎛️ **Menú del juego (F10)** con el estilo del juego, en **portugués, inglés y español**.
- 📱 **Android** con controles táctiles que se ocultan cuando hay un mando físico.

### 📥 Instalación rápida
- **Traducción (emulador o consola):** descarga `Saiyuki-PTBR-patch.zip` de las [releases](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/releases/latest), aplica el `.ppf` con PPF-O-Matic o Rom Patcher JS y juega en cualquier emulador de PS1.
- **Windows / Android (remaster):** parchea tu disco y compila el port con él siguiendo [COMPILAR.md](docs/es/COMPILAR.md). En Android, copia el disco parcheado a `Android/data/br.saiyuki.remaster/files/disc/`.

📖 Guía completa: **[docs/es/GUIA.md](docs/es/GUIA.md)** · Compilar: **[docs/es/COMPILAR.md](docs/es/COMPILAR.md)** · Capturas: **[Galería](#galeria)**

### 🤝 Cómo ayudar
Juega y **[reporta](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/issues/new/choose)** errores de texto, frases cortadas o cierres, con una captura y el lugar donde ocurrió.

---

## 🙏 Créditos · Credits · Créditos

| | |
|---|---|
| Jogo original · Original game · Juego original | *Saiyuki: Journey West* © 1999/2001 KOEI |
| Recompilador e runtime | [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp) (PolyForm Noncommercial 1.0.0) |
| Launcher e menus | [recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui) (MIT) |
| BIOS livre | [OpenBIOS do PCSX-Redux](https://github.com/grumpycoders/pcsx-redux) (MIT) |
| Ampliação do cenário | [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) (BSD-3-Clause), usado só para gerar as texturas |
| Tradução, ferramentas e remaster | LUUKASR1 |

O código deste repositório está sob a [licença MIT](LICENSE). Os submódulos e as bibliotecas usadas têm as próprias licenças: veja [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Por causa da licença do PSXRecomp, os executáveis só podem ser usados sem fins comerciais. *Saiyuki: Journey West* é marca da KOEI TECMO. Este projeto não tem ligação com a empresa.
