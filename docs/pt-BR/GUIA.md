# Guia — Saiyuki: Journey West PT-BR + Remaster

[🇧🇷 Português](GUIA.md) · [🇺🇸 English](../en/GUIDE.md) · [🇪🇸 Español](../es/GUIA.md) · [⬅ Voltar ao README](../../README.md)

> Nada do jogo vem nas releases. Você precisa do seu próprio disco **Saiyuki: Journey West (USA), SLUS-01381**, copiado do console para um arquivo `.bin` + `.cue`.
> A release traz só o patch da tradução. O executável do PC e o APK contêm o código do jogo recompilado, então cada um compila o seu com o próprio disco: veja [COMPILAR.md](COMPILAR.md).

## Índice
1. [Aplicar a tradução (patch PPF)](#1-aplicar-a-tradução-patch-ppf)
2. [Windows](#2-windows)
3. [Android](#3-android)
4. [Controles](#4-controles)
5. [Menu do jogo (F10)](#5-menu-do-jogo-f10)
6. [Opções do remaster (mods)](#6-opções-do-remaster-mods)
7. [Saves](#7-saves)
8. [Problemas comuns](#8-problemas-comuns)

## 1. Aplicar a tradução (patch PPF)

Disco base: **um único `.bin`** com 522.226.320 bytes e SHA-1 `c945fb365b6e1407ce681d2fae64c6a29f4cb61c`.

- **PPF-O-Matic** ou **[Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/):** escolha o `.bin` original e o `Saiyuki - Journey West (PT-BR).ppf`. O patch altera o próprio arquivo, então **guarde uma cópia do original**.
- **Python 3** (confere o SHA-1 antes e depois e cria o `.cue`):
  ```
  python saiyuki_ppf.py apply "Saiyuki - Journey West (USA).bin" "Saiyuki - Journey West (PT-BR).ppf" "Saiyuki - Journey West (PT-BR).bin"
  ```

Resultado esperado: SHA-1 `dbd137e0c9c7c143c08abc1e68bc9b3ed9194647`.
O disco traduzido também funciona em emuladores de PS1 e no console, gravado em CD.

## 2. Windows

1. Compile o port seguindo [COMPILAR.md](COMPILAR.md). A pasta do jogo é `SaiyukiRecomp/build/quick`, com o exe, `libc++.dll` e `libunwind.dll`.
2. Coloque o disco traduzido na pasta `disc`, ao lado do exe, com estes nomes:
   ```
   disc\Saiyuki - Journey West (PT-BR).bin
   disc\Saiyuki - Journey West (PT-BR).cue
   ```
3. Abra `Saiyuki_-_Journey_West.exe`.

O executável já tem o código do jogo traduzido, por isso **só funciona com o disco PT-BR**.
A BIOS livre (OpenBIOS) já vem junto. Não é preciso BIOS da Sony.

## 3. Android

Requisitos: Android 10 ou mais novo, processador arm64 e OpenGL ES 3.2.

1. Instale o `SaiyukiRemaster.apk` gerado em [COMPILAR.md](COMPILAR.md#5-apk-para-android). Se pedir, permita a instalação de fontes desconhecidas. Abra o app uma vez para ele criar as pastas.
2. Copie o `.bin` e o `.cue` traduzidos para:
   ```
   Android/data/br.saiyuki.remaster/files/disc/
   ```
   O app usa o primeiro `.cue` dessa pasta.
3. Abra o app de novo.

**Controle de toque:** sem controle físico, os botões aparecem na tela: D-pad, △ ○ ✕ □, L1/L2/R1/R2, Select, Start e **MENU**, que abre o menu do jogo. Dá para deslizar o dedo entre as direções e entre os botões. Ao ligar um controle Bluetooth ou USB, ou num aparelho com controle embutido, os botões somem sozinhos.
Para forçar, crie `files/touch.txt` com `on` (sempre mostrar) ou `off` (nunca mostrar).

**Trazer saves do PC:** copie os arquivos para `files/import/` mantendo as pastas (por exemplo, `import/saves/card1.mcd`). O app move tudo ao abrir.

## 4. Controles

| PS1 | Teclado | Controle Xbox | Controle PlayStation |
|---|---|---|---|
| Direcional | Setas | D-pad / analógico | D-pad / analógico |
| ✕ confirmar | X | A | ✕ |
| ○ voltar | S | B | ○ |
| □ | Z | X | □ |
| △ menu de comando (batalha) | A | Y | △ |
| L1 / R1 / L2 / R2 | Q / W / E / R | LB / RB / LT / RT | L1 / R1 / L2 / R2 |
| Start / Select | Enter / Shift direito | Menu / Exibir | Options / Share |
| Menu do jogo | **F10** | Exibir + L3 | Share + L3 |

As teclas podem ser trocadas em F10 → Controles, ou nos arquivos `input.ini` e `keybinds.ini`.
Na batalha, △ abre o menu de comando e ✕ confirma.

## 5. Menu do jogo (F10)

No PC, use **F10**. No controle, use **Select + L3**; no Android, há também o botão **MENU** na tela. Navegue com o D-pad, confirme com ✕ e volte com ○.

- **Tela:** tela cheia, escala da janela, filtros.
- **Áudio, Gráficos e Controles.**
- **Sistema → Idioma:** Português (BR), English ou Español. Muda só os menus; o texto do jogo continua em português. A escolha fica salva em `ui_language.txt`.
- **Mods:** liga e desliga as opções do remaster.

## 6. Opções do remaster (mods)

Em F10 → Mods:

| Opção | O que faz |
|---|---|
| Widescreen | 16:9 ou 21:9, com o HUD nas bordas |
| 60 FPS | Passa de 30 para 60 fps. Chega a 120/144 Hz com render thread e present thread ligados e sem FXAA |
| Texturas em HD | Cenário (chão, pedras, madeira, árvores) ampliado 4x com IA e HUD redesenhado. Precisa do renderizador OpenGL. Não ligue junto com outro pacote de texturas HD |
| Texto em HD | Letras dos diálogos e menus redesenhadas em alta resolução |
| Iluminação | Luz e brilho suaves, com intensidade de 0 a 200%. Só no OpenGL |

Algumas opções reiniciam o jogo ao fechar o menu; faça um save antes.

## 7. Saves

- **Cartão de memória:** pasta `saves` no PC e `files/saves` no Android.
- **Savestates:** pelo menu F10, em `saves/openbios`.

## 8. Problemas comuns

| Problema | Solução |
|---|---|
| O jogo não abre ou pede o disco | Confira se o `.bin` e o `.cue` em PT-BR estão na pasta `disc` com os nomes certos e se o SHA-1 é `dbd137e0…` |
| O exe fecha na hora (erro `0xC0000135`) | Faltam `libc++.dll` e `libunwind.dll` ao lado do exe: copie da pasta `bin` do llvm-mingw |
| As texturas HD não aparecem | Use o renderizador OpenGL. No Vulkan, o pacote carrega, mas a arte continua a original |
| O texto aparece em inglês | O disco não está traduzido ou o patch foi aplicado num `.bin` diferente |

Achou um erro de tradução ou um travamento? [Abra uma issue](https://github.com/LUUKASR1/saiyuki-journey-west-recomp/issues/new/choose) com um print e o lugar onde aconteceu.
