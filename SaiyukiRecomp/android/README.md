# Saiyuki Remaster — Android (arm64-v8a, Android 10+)

Build sem Gradle: o runtime vira `libmain.so`, carregado pela Activity Java do SDL3.

## Ferramentas (já instaladas em `D:\Sayuki\Android`)
- `sdk\` — NDK r28c, plataforma android-35, build-tools 35.0.1, platform-tools (adb), cmdline-tools
- `jdk-17\` — Microsoft OpenJDK 17 (javac, d8, apksigner)
- `SDL3-3.4.10\` — código do SDL (mesma versão do PC); `sdl3-arm64\` — `libSDL3.so` compilado
- `vulkan_from_ndk\` — headers Vulkan + `glslc` do NDK, usados como `VULKAN_SDK`

## Compilar
```bash
# 1. biblioteca nativa (Git Bash, em D:/Sayuki/SaiyukiRecomp)
export PATH="/d/Sayuki/Toolchain/bin:$PATH" VULKAN_SDK=D:/Sayuki/Android/vulkan_from_ndk
cmake --build build/android
# 2. APK
bash android/build_apk.sh      # -> android/out/SaiyukiRemaster.apk
```
Configuração inicial do `build/android` (já feita): toolchain do NDK, `ANDROID_ABI=arm64-v8a`,
`ANDROID_PLATFORM=android-29`, `SDL3_DIR=D:/Sayuki/Android/sdl3-arm64/lib/cmake/SDL3`.
O BIOS livre (OpenBIOS) gerado vem do build do PC (`build/quick/generated/bios` copiado para
`build/android/generated/bios`), porque o emissor é uma ferramenta de host.

## Instalar
Celular com depuração USB ligada, conectado ao PC:
```powershell
powershell -ExecutionPolicy Bypass -File D:\Sayuki\SaiyukiRecomp\android\install_android.ps1
```
Na primeira abertura, a `SetupActivity` pede o jogo: o jogador escolhe o `.bin` original (ou um `.zip` com ele), o app aplica a tradução e grava o disco em `files/disc/`. Também dá para copiar um disco direto para `/sdcard/Android/data/br.saiyuki.remaster/files/disc/` (o app prefere o `.cue` PT-BR; um `.cue` original é traduzido pelo runtime).
Os dados do jogo (game.toml, mods, assets, OpenBIOS) vêm dentro do APK e são copiados para
`files/` na primeira abertura de cada versão instalada.

- **Trazer saves do PC:** copie para `files/import/` mantendo as pastas (ex.: `import/saves/card1.mcd`,
  `import/saves/openbios/state_*_slot08.pst`); o app move tudo para `files/` ao abrir.
- **Log:** `adb logcat -s psxrecomp SDL` (a saída do runtime vai para o logcat).
- **Desenvolvimento:** `files/env.txt` (linhas `CHAVE=valor`, variáveis do runtime) e `files/args.txt`
  (um argumento por linha). Ex.: `PSX_DEBUG_SERVER=1` + `--debug-port`/`4370`, depois
  `adb forward tcp:4370 tcp:4370` e `tools/dbg.py` funciona como no PC.

## O que mudou no código para o Android
- `psx_fiber.c`: troca de contexto ARM64 em assembly (bionic não tem `swapcontext`).
- `runtime.cmake`: no Android o alvo é `add_library(SHARED)` + `android log`.
- `recomp_gl.cmake`: no Android liga `GLESv3 EGL`.
- `main.cpp`: no Android, `argv[0]` e o diretório de trabalho apontam para a pasta externa do app;
  stdout/stderr vão para o logcat; a janela abre em tela cheia.
- `gpu_vk_renderer.c`: swapchain com transformação identidade (tela nativa em retrato, como no Odin);
  recria a superfície Vulkan quando o Android a destrói (app em segundo plano).
- `gpu_gl_renderer.c`: `glClearDepth` → `glClearDepthf`; despejo estéreo (só depuração) sem `glGetTexImage`.
- **OpenGL ES 3.2 (padrão desde 2026-12-14):** o app inicia com `--renderer opengl`.
  - `main.cpp` pede contexto ES 3.2 no Android, ou no PC com `PSX_GL_ES=1` (o driver NVIDIA oferece ES, o que permite testar no PC).
  - `gpu_gl_renderer.c` (`gl_es_source`): troca o `#version 330` dos shaders por `#version 320 es` + `GL_NV_shader_noperspective_interpolation` + `GL_EXT_blend_func_extended` + precisão highp.
  - O blend de duas fontes usa `glBindFragDataLocationIndexedEXT`.
  - Leituras BGRA, RGB e `RED_INTEGER`/16 bits passam por `gl_read_bgra`/`gl_read_px`, que leem RGBA ou `RGBA_INTEGER` e reorganizam na CPU. Os uploads BGRA trocam R/B (`gl_upload_bgra`).
  - Extensões conferidas no Adreno 740: `EXT_blend_func_extended`, `NV_shader_noperspective_interpolation`, `EXT_color_buffer_float` e `EXT_texture_format_BGRA8888`.
  - Para voltar ao Vulkan: `files/args.txt` com `--renderer` e `vulkan`.
- `launcher_imgui.cpp`: nome SDL3 de `SDL_GetAndroidInternalStoragePath`.

## Testado (2026-12-14) — AYN Odin 2 Portal (Snapdragon 8 Gen 2, Adreno 740, Android 13)
- Vulkan, 1920x1080 tela cheia; abertura (FMV), batalha com widescreen 16:9, HUD nos cantos e fps60.
- Sanzo andando: 60 apresentações/s, 0 quadros lentos, pior quadro 5 ms, CPU 38%, 48 °C.
- Controle embutido reconhecido; sair (Home) e voltar recria a superfície e continua o jogo.

## Limites conhecidos
- Testado em OpenGL ES no Odin (2026-12-14): HUD em HD, Texto em HD e Iluminação iguais ao PC; batalha a ~59,6 fps.
- No Vulkan, HUD em HD, HUD suave, Texto em HD e Iluminação não aparecem (o pacote carrega, mas fica a arte original).
- Sem consultas de tempo da GPU no ES: `frame_perf` não tem amostras.
- **Controle na tela de toque (2026-12-14):** `android/java/br/saiyuki/remaster/TouchOverlay.java`, por cima do jogo, no estilo das janelas do jogo.
  - Botões: D-pad de 8 direções (dá para deslizar entre elas); Triângulo, Bola, X e Quadrado (também deslizáveis); L1, L2, R1 e R2; Select, Start e MENU (Select+L3).
  - Só aparece sem controle físico: o `InputDeviceListener` acompanha os controles conectados. `files/touch.txt` com `on` ou `off` força.
  - Nativo (`main.cpp`): `Java_br_saiyuki_remaster_TouchOverlay_nativeSetPad` grava a palavra do pad, e `host_pad_layer` a entrega como pad do P1, como a camada host de depuração. Os botões que mudam também viram eventos `SDL_EVENT_GAMEPAD_BUTTON_*`, porque é assim que o menu do jogo abre (Select+L3) e navega.
  - A view repete as flags de tela cheia imersiva. Sem isso, a barra de navegação voltava e cobria a parte de baixo.
  - Testado no Odin com `touch.txt=on`: X, baixo, L1 e START chegam ao jogo com os bits certos. MENU abre e fecha o menu, e o D-pad navega nele. No modo automático, os botões ficam escondidos no Odin.
- Reinício rápido do menu (troca de mod, "Restart game"): funciona desde 2026-12-14.
  - `host_overlay.c`: no Android, `psx_relaunch_self_with` chama `SaiyukiActivity.relaunch()` por JNI.
  - `RelaunchActivity` (processo `:relaunch`) encerra o processo do jogo e abre a activity de novo.
  - Testado no Odin: menu F10 → Mods → Playable Replays desligado → ao fechar o menu, o jogo reabriu num processo novo, e a escolha ficou gravada.
- Padrões do APK (`android/state.default.toml` → `mods/state.toml`): gravação de diagnóstico e de replay desligadas. Vale só para instalação nova; numa atualização, `copyTree` mantém o `state.toml` do aparelho.
- No Odin de testes ainda está ligada a gravação de diagnóstico, de antes desse padrão: `saves/diagnostics` ocupa 125 MB. Desligue em F10 → Mods → Diagnostics.
- Menu do jogo em português, inglês ou espanhol (Sistema → Idioma; grava `files/ui_language.txt`), com o tema do jogo (`assets/theme_game.ini`).
