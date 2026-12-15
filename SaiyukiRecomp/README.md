# SaiyukiRecomp — port nativo

Projeto do [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp) para *Saiyuki: Journey West* (SLUS-01381).
Como compilar: [docs/pt-BR/COMPILAR.md](../docs/pt-BR/COMPILAR.md) · [docs/en/BUILD.md](../docs/en/BUILD.md) · [docs/es/COMPILAR.md](../docs/es/COMPILAR.md).

| Pasta | Conteúdo |
|---|---|
| `src/` | Código do remaster: 60 fps, texto em HD, ajustes do HUD (`saiyuki_hdfont.h` é gerado por `tools/saiyuki_hdfont.py`) |
| `mods/` | Pacote `saiyuki.remaster` (opções de F10 → Mods); as texturas HD em `replacements/` são geradas localmente |
| `android/` | Activity, controle de toque (`TouchOverlay.java`), `build_apk.sh` |
| `launcher_assets/` | Tema do menu no estilo do jogo |
| `assets/`, `android/res/` | Ícones do exe, da janela e do app (gerados por `tools/saiyuki_icon.py` a partir do retrato do Sanzo em HD) |
| `patches/` | Mudanças nos submódulos `psxrecomp` e `recomp-ui` (`apply.ps1` / `apply.sh`) |
| `hud_hd/scenery_alpha.txt` | Texturas com transparência que entram no cenário HD |
