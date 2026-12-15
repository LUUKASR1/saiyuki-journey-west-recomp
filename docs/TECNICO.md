# Saiyuki: Journey West — Tradução PT-BR + Port nativo

Jogo: **Saiyuki: Journey West (USA)**, SLUS-01381, Koei 2001. Imagem: 1 trilha MODE2/2352, 222.035 setores, sem faixas de áudio.

## Formatos descobertos

| Arquivo | Conteúdo |
|---|---|
| `SLUS_013.81` | Executável principal. Dicionário DTE em `0xDA6D0–0xDA78F` (48 entradas, ordem inversa: `0xB0`="You" em `0xDA78C` … `0xDF`=".." em `0xDA6D0`) |
| `BIN/SAI*.BIN` | Overlays de código (main, cidade, filmes, efeitos `SAIVEF0–K`, mapa-múndi, histórico) |
| `DATA/??EVENT[F\|M].DAT` | Scripts e diálogos. F = protagonista feminina, M = masculino |
| `GRP/FONT.GRP` | Fontes: ícones, fonte 8×8 só maiúsculas e a fonte do diálogo/menus 8×12 (ver abaixo) |
| `GRP/STNAME.GRP`, `WPNAME.GRP`, `PACK.GRP`, `STARTUP.GRP` | Textos desenhados em imagem: nome da fase, aviso da batalha, resultado, títulos, mapa-múndi (ver "Gráficos") |
| `MOVIE/*.STR`, `*.XA` | FMVs/áudio (Form 2, não extraídos) |

### Eventos (`*EVENT*.DAT`)
- Slots de `0x3000` bytes. `u32 N`; linhas 1..N-1 = instruções de 32 bytes (`u32 opcode` + 7 args); linha N = `FFFFFFFF`; texto em `N*0x20+0x20`; strings terminadas em `00`; resto = zeros.
- Opcodes `0x28`, `0x29` e `0x2A` guardam no **campo 4** o offset da fala relativo ao início do texto. A ferramenta remapeia esses offsets automaticamente.
- Codificação: ASCII + DTE `0xB0–0xDF`; `0x0A` = quebra de linha; `\D` = código de controle. Nenhum byte `0x80–0xAF`/`0xE0–0xFF` é usado no texto, então esses valores ficam livres para os acentos.
- Espaço livre por slot: no mínimo 845 bytes. Na prática há folga para o PT-BR.
- Volume: **4.317 falas / ~184 mil caracteres** (versão M). A versão F difere em ~10% das linhas.

## Ferramentas
- `tools/saiyuki_text.ps1 -Mode dump|stats|insert [-Ptbr]`: extrai e reinsere o texto. Ida e volta validada byte a byte nos 10 arquivos. `-Ptbr` no dump mostra os acentos de um .DAT já traduzido.
- `script_en/*.txt`: texto original extraído. Traduzir só o que vem depois da tag `<slot.idx>`.
- `script_ptbr/*.txt`: tradução (mesmas tags). Pronto: **ABEVENTM** (1.319 falas), **MSEVENTM** (1.541, início do jogo), **BBEVENTM** (1.182), **MBEVENTM** (211, tutoriais e falas de batalha) e **EBEVENTM** (64). Toda a versão masculina está traduzida. Glossário no fim.
- Versões F (Sanzo mulher, chamada Genjo no início): **todas traduzidas** (ABEVENTF 1.324, MSEVENTF 1.537, BBEVENTF 1.184, MBEVENTF 213, EBEVENTF 64). `tools/saiyuki_fdraft.py` copia a tradução M onde o inglês é igual (4.060 falas) e marca com `@@` as 262 que mudam; essas ficam em `_parts/*EVENTF_trad.tsv`. As correções de concordância (a Sanzo, obrigada, sozinha, sacerdotisa, monja, Senhora Sanzo) ficam em `_parts/*EVENTF_gen.tsv`. Quando não dá para saber quem fala, a fala fica neutra ("Agradeço" em vez de "Obrigado/a").
- **Não traduzir** nomes de armas, armaduras, acessórios, itens, magias, golpes e técnicas (IronRing, StunWind, Werechange, Angel fruit, Star Ore, Wind Crystal...). `tools/saiyuki_names.py <SLUS orig> <NOME...>` lê esses nomes das tabelas do EXE (`0xC3C3C–0xC4E20` e `0xC5100–0xC5738`) e aponta falas que os alteraram. Ignore os falsos positivos de palavra comum (lightning, strength, clothes, earthquake).
- `tools/saiyuki_assemble.py <NOME> [--check]`: monta o roteiro a partir de `script_ptbr/_parts/<NOME>_NN.txt` e confere tags (contra `script_en`) e caracteres proibidos. Não sobrescreve um roteiro já corrigido.
- `tools/saiyuki_setlines.py <roteiro> <trocas.tsv>`: troca falas pela tag (`slot.idx<TAB>texto`).
- `tools/saiyuki_fit.py <SLUS PT-BR> <roteiro.txt>`: simula a quebra de linha do jogo e lista falas com mais de 3 linhas.
- `tools/saiyuki_ptbr_font.py`: gera `build_ptbr/files/GRP/FONT.GRP` + `SLUS_013.81` com os 18 glifos acentuados e as larguras.
- `tools/saiyuki_patch.py <bin orig> <bin saída> build_ptbr/files`: injeta os arquivos no lugar (mesmo LBA) e recalcula EDC/ECC (autoteste: `--selftest`). Gera o `.cue`.
- `tools/dbg.py`: cliente do servidor de depuração do port (`press`, `seq`, `ram`, `peek`, `poke` via `write_bulk`).
- `tools/saiyuki_iso.py <bin> list | get <CAMINHO ISO> <saída>`: lista e extrai arquivos do disco.
- `tools/saiyuki_grp.py build [--preview PASTA]`: traduz os gráficos lendo `script_ptbr/GRP.tsv` (`chave<TAB>inglês<TAB>pt | alternativa | ...`; usa a primeira alternativa que cabe). Gera `WPNAME`, `STNAME`, `PACK` e `STARTUP.GRP` em `build_ptbr/files/GRP`. Usa `saiyuki_glyphs.py` (recorta letras das próprias imagens e monta acentos) e `saiyuki_ttf.py` (texto em fonte do Windows para botões, menu e mapa).

### Gerar o disco PT-BR
```
python -I tools/saiyuki_ptbr_font.py extracted/GRP/FONT.GRP extracted/SLUS_013.81 build_ptbr/files
python -I tools/saiyuki_exetext.py insert
tools/saiyuki_text.ps1 -Mode insert -File extracted/DATA/ABEVENTM.DAT -Txt script_ptbr/ABEVENTM.txt -Out build_ptbr/files/DATA/ABEVENTM.DAT
tools/saiyuki_text.ps1 -Mode insert -File extracted/DATA/MSEVENTM.DAT -Txt script_ptbr/MSEVENTM.txt -Out build_ptbr/files/DATA/MSEVENTM.DAT
tools/saiyuki_text.ps1 -Mode insert -File extracted/DATA/BBEVENTM.DAT -Txt script_ptbr/BBEVENTM.txt -Out build_ptbr/files/DATA/BBEVENTM.DAT
tools/saiyuki_text.ps1 -Mode insert -File extracted/DATA/MBEVENTM.DAT -Txt script_ptbr/MBEVENTM.txt -Out build_ptbr/files/DATA/MBEVENTM.DAT
tools/saiyuki_text.ps1 -Mode insert -File extracted/DATA/EBEVENTM.DAT -Txt script_ptbr/EBEVENTM.txt -Out build_ptbr/files/DATA/EBEVENTM.DAT
# versões F: mesmo comando trocando M por F (ABEVENTF, MSEVENTF, BBEVENTF, MBEVENTF, EBEVENTF)
python -I tools/saiyuki_grp.py build
python -I tools/saiyuki_patch.py "Saiyuki - Journey West (USA).bin" "build_ptbr/Saiyuki - Journey West (PT-BR).bin" build_ptbr/files
```

### Fontes e texto na tela
- `GRP/FONT.GRP`: ícones de botão 12×12 em 1bpp (primeiros 0xB4 bytes) + fonte 8×8 em 4bpp, 32 bytes por glifo, a partir de `0x10`. Tem só números, símbolos e A–Z (glifos `0x11–0x3D`, ordem própria). Visualizador: `tools/saiyuki_font.ps1`.
- **Fonte do diálogo e dos menus** (não é a da BIOS): também no `FONT.GRP`, glifo(c) = `0x6A8 + c*0x30`, 8×12 px em 4bpp (nibble baixo = esquerda), tinta `0xF` e sombra `0xA` 1 px à direita. É indexada pelo próprio código ASCII. Na RAM, o `FONT.GRP` inteiro fica em `0x80117188`.
- **Larguras**: tabela de u32 no `SLUS_013.81`, entrada(c) = `0xA677C + c*4` (RAM `0x800B5F7C + c*4`), valor = largura + 1. Os códigos ≥ 0x80 não têm entrada (logo depois vêm outros dados), por isso os acentos reaproveitam ASCII sem uso.
- **Acentos** (mesmo mapa em `saiyuki_text.ps1` e `saiyuki_ptbr_font.py`): á=`[` à=`]` â=`^` ã=`_` é=`` ` `` ê=`{` í=`|` ó=`}` ô=`~` õ=`@` ú=`$` ç=`*` É=`=` Á=`;` Í=`"` Ó=`<` Ú=`>` À=`&`. O `#` fica livre porque o EXE usa `#%02W`. Na tradução, não use aspas duplas nem `&`; para aspas, use `'` ou `\D`. Sem glifo: Â Ê Ô Ã Õ Ç maiúsculos (o encoder tira o acento).
- **Caixa de diálogo**: 192 px úteis × **3 linhas**, com quebra automática por palavra (calibrado no jogo). Com 4 linhas ou mais, o texto se sobrepõe.
- O jogo renderiza cada frase na CPU e envia para a VRAM como textura 4bpp (perto de x≈950–990, em palavras de 16 bits).
- Textos de menu, itens, magias, inimigos e missões: ASCII puro no `SLUS_013.81` (`0xB3000–0xDC000`). RAM = offset + `0x8000F800`. **Traduzido** (2.503 de 2.812 linhas; o resto são nomes e códigos que ficam como estão).
  - Mapeamento (`python -I tools/saiyuki_exescan.py <saida.json>`): 3.375 strings. As falas começam com o byte ESC (`0x1B`): `{e}ML#####`/`{e}MR#####` = janela com retrato (os 3 últimos dígitos são o personagem: 000 Sanzo, 001 Goku, 002 Hakkai, 003 Ryorin, 004 Gojo, 005 Kikka, 006 Genshi, 007 Tessen, 008 Taurus, 009 Kinrei, 010 Ginrei, 011 Reikan), `{e}C5`/`{e}C7` = cor. Só 34 strings ficam sem referência.
  - `tools/saiyuki_exetext.py extract` gera `script_en/SLUS_013.81.txt` (`<OFF> texto` = realocável; `<OFF!N> texto` = fixa, cabe em N bytes). `insert [--check]` lê `script_ptbr/SLUS_013.81.txt` (montado de `_parts/SLUS_NN.txt`), reempacota as strings realocáveis no espaço delas (sobram ~20 KB) e reescreve os ponteiros no SLUS e nas cópias de `BIN/SAICITY.BIN` e `BIN/SAIHIS.BIN`. Parte do `build_ptbr/files/SLUS_013.81` (mantém a fonte), então rode depois do `saiyuki_ptbr_font.py`.
  - `tools/saiyuki_exewidth.py`: compara a largura em pixels do PT com a do inglês (por caixa de tela: objetivos, local do save, descrições, diários, missões, lugares, nomes curtos; nas falas `ML/MR`, máximo de 3 linhas).
  - Não mexer: tabelas de nomes (`0xC3C3C–0xC50F4`, `0xC5100–0xC5738`), nomes curtos de itens/golpes (`0xDB304+`), inimigos, e os pares de letras em `0xDA704–0xDA78C` (dicionário de compressão do texto). Strings com o ícone de botão (bytes `81 7E`, em `D1281`, `D230A`…) começam com `{x7E}` e ficam sem acento.
  - O aviso "Objective", os títulos de capítulo, o menu do título e o mapa-múndi são imagens: ver "Gráficos".

### Gráficos (GRP)
Tudo 4bpp/8bpp com CLUT de 16 bits. Traduzido por `saiyuki_grp.py`; o tamanho dos arquivos não muda.
- `WPNAME.GRP`: 133 entradas de `0x80E0` (cabeçalho `0x20` + imagem 256×256 4bpp + 6 CLUTs). Faixas: "Battle!" (linhas 2–52), "Objective" (64–102), objetivo (126–152); 33 objetivos únicos. A tela de resultado fica em `0x42F460` (sem cabeçalho) + 13 CLUTs: "Victory", "Level Up!" e 10 botões.
- `STNAME.GRP`: cabeçalho `0xA0` + 62 imagens de `0x8000` (256×256 4bpp); 1–61 = nome do lugar (linhas 24–66) e subtítulo (68–96). Vai para a VRAM em (896,256).
- `PACK.GRP`: tabela de offsets no SLUS em `0xAE4A8` (37 imagens + fim) e tamanhos (u16 w,h) em `0xAE540`. Imagem 2 = menu do título (200×152 4bpp, células 96×16) e "PRESS START BUTTON" (camada de preenchimento + contorno 16 linhas acima). 23–27 = títulos de capítulo (320×240 8bpp + CLUT de 256): o texto é apagado por difusão e redesenhado com a fonte dos nomes de lugar. 30/32/34/36 = rótulos do mapa-múndi (512×256 4bpp, células 64×24 a partir de y=48; CLUTs em rampa: 1 = claro … 11 = escuro, 12–15 = contorno) e "Menu/List" no rodapé.
- `STARTUP.GRP`: "Select Character" em 320×240 8bpp no início, CLUT em `0x12C00`; o fundo se repete a cada 64 px, então o texto é apagado copiando o padrão.
- `SPRITE.GRP` (HUD de batalha): 424×272 4bpp (pitch 212) + 13 CLUTs em 0xE140; VRAM (854,0), carregado no boot (savestates antigos trazem a versão velha). Siglas em células 24×16 a partir de x=168 (linhas y=16 e y=32), fonte de pixel 5×9 com preenchimento 14 extraída das próprias siglas (+ T/Q/L/O/U desenhados à mão); bordas aprendidas por vizinhança 3×3. Siglas PT seguem o EXE (OFF=ATQ, War=Luta…): LUTA MAG VEL SOR ATQ DEF ATM DFM MOV ARM / ALC ÁREA EFT ESP CUR ABS PRE COND. Também: PREÇO, ERRO (MISS), "Nível +1!" (grande e 5 pequenos), Medalha, botões "Nível Were"/"Exp Were". Ficam: LV/EXP/HP/MP, LEFT/INV, START/SELECT/L/R.
- `CARD.GRP` (minijogo de cartas): 512×256 4bpp + CLUTs em 0x10000. Medalha, Banca (botão e painel), Pontos, Você, e os cursivos Vai! (Deal!), Ganhou! (Win!), Perdeu (Lose, girado 24°) via `_script` (cor por profundidade/linha aprendida do original, Segoe Print). GAME OVER e 役 ficam. `STITLE.GRP` (kanji) não precisa.

## Port nativo (PSXRecomp)
- Projeto: `SaiyukiRecomp/` (gerado por `psxrecomp/tools/title.py add`). 3.859 funções recompiladas em C.
- Build de desenvolvimento (sem BIOS da Sony, usa OpenBIOS):
  `python tools/title.py build --project-root SaiyukiRecomp --mode quick --disc "<cue>"` com `PSXRECOMP_TOOLCHAIN_DIR=<toolchain>` e `Toolchain\bin` no PATH.
- O `--mode release` exige `SCPH1001.BIN` (BIOS original, extraída do próprio console). Ela nunca vai no pacote.
- Copie `libc++.dll` e `libunwind.dll` de `Toolchain\bin` para a pasta do exe. Sem elas o exe fecha com `0xC0000135`.
- Executar: `Saiyuki_-_Journey_West.exe --no-launcher --disc "<cue>"`. Para depurar, use `PSX_DEBUG_SERVER=1` e `--debug-port 4370` (`tools/debug_client.py`).
- Controle no `press` do debug é **ativo em baixo**: solto = `0xFFFF`; Start = `0xFFF7`, × = `0xBFFF`, ○ = `0xDFFF`, ↓ = `0xFFBF`, ↑ = `0xFFEF`.
- Status: abertura, título, menus, seleção de personagem, prólogo e primeiro mapa funcionando nativamente. Também roda o disco PT-BR: o diálogo de abertura (MSEVENTM) aparece em português, com acentos.
- Teste rápido da batalha: Novo jogo → apertar × (~550 vezes, 0,5 s) até a Rocha do Macaco; no turno, △ abre o menu de comando.
- Screenshot pelo debug: `{"cmd":"screenshot","path":"<png>"}` (320×240, mais confiável que capturar a janela).
- Debug útil: `write_bulk` (addr em hex como string, até 1024 bytes), `read_ram`, `vram_peek`, `savestate {slot, op: save|load}`.

## Roteiro
1. **Tradução**: ~~fonte com acentos~~ → ~~injetor BIN com EDC/ECC~~ → ~~ABEVENTM~~ → ~~MSEVENTM~~ → ~~BBEVENTM~~ → ~~MBEVENTM~~ → ~~EBEVENTM~~ → ~~versões F~~ (reaproveitar a M e passar para o feminino o que se refere à Sanzo) → ~~menus, descrições, diário, missões e falas de loja (EXE)~~ → ~~gráficos (GRP)~~.
2. **Port nativo**: [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp), recompilação estática. Os overlays são resolvidos por AOT sharding. Já traz widescreen, resolução interna, PGXP, mods `.psxmod` e tabelas de tradução.
3. **Remaster**: adicionar o que o PSXRecomp não tem: interpolação 60–120 fps, filtro de textura e pacotes de texturas HD, HUD nova, menu de mods e, por fim, Android (SDL3 + GLES).
   - Já vem pronto no runtime: o launcher (sem `--no-launcher`) tem as páginas Display/PGXP/General e os presets Faithful/Best. Opções: resolução 1x–32x/1080p/4K, filtro de textura nearest/bilinear/**stable** (só no 3D)/xBR, FXAA/FXAA HQ, mipmaps + anisotrópico, dithering fine, bloom, CRT/scanlines, cadeia `.pfx`, PGXP (vértice, perspectiva, culling), áudio HQ, rewind e pacotes de textura HD no formato DuckStation (`HD_TEXTURE_PACKS.md`). O jogador guarda as escolhas em `settings.toml`, ao lado do exe.
   - Baseline do Saiyuki (`game.toml [video]`): 4x, `stable`, FXAA HQ, dithering fine, filtro bicúbico nas FMVs, PGXP de vértice e de perspectiva. Conferido com `screenshot_hires` (1280×960): terreno liso, sprites e HUD nítidos.
   - O jogo desenha a **30 fps**: na câmera, cada quadro dura 2 vblanks (`display_ring_get`); as animações dos sprites mudam a cada 8.
   - **Widescreen (feito):** pacote `SaiyukiRecomp/mods/preloaded/packages/saiyuki.remaster/1.0.0` (feature `widescreen`, ligada por padrão, opção `aspect` 16:9 ou 21:9) mais o plugin `src/saiyuki_remaster.c` (`saiyuki.widescreen` → `psx_mod_set_fixed_display_aspect`, ligado via `title.toml [build] hook_sources`). Em `game.toml [widescreen]`: `gte_game_mode` (a batalha não usa sprite tags; a detecção é por GTE), `nw_backdrop` (céu e chão são 2 quads 0x38 em degradê do tamanho da tela) e `hud_sprt_squash`/`auto_ui_squash`. Correção no runtime (`psxrecomp/runtime/src/gpu.c`, `ws_nw_backdrop_stretch_quad`): o teste agora considera o draw offset, porque o Saiyuki desenha com a origem no centro (−160..160). Conferido com `present_shot` em 1280×720: batalha com céu e chão na tela toda, mapa maior nas laterais, HUD e menus sem esticar. Ainda não visto em 16:9: mapa-múndi, eventos e FMV (devem cair para 4:3 sozinhos) e o 21:9.
   - **60 fps (feito, v2: câmera + personagens):** feature `fps60` do mesmo pacote, ligada por padrão, plugin `saiyuki.fps60` em `src/saiyuki_remaster.c`.
     - Não dá para tirar o VSync extra do limitador `0x8002271C` (`0x800227DC`): a lógica é por quadro, então o jogo roda 2× mais rápido. Por isso a solução é interpolar.
     - Na entrada do GsDrawOt (`0x800A8D48`, `game.toml [recompiler] mod_function_entry_funcs`) o plugin lê a OT do quadro N+1 e a câmera (MATRIX `0x800E4F2C`, TR em +0x14). A câmera é ortográfica, então um pan desloca o mundo exatamente por ΔTR.
     - O plugin monta um quadro intermediário só com a camada do mundo (GsOT L5 `0x801331E8`) deslocada; HUD (L4), fundo e menus ficam fixos. O quadro é desenhado com `psx_presentation_gpu_render` e mostrado no vblank repetido pelo *presentation provider*.
     - Cada primitiva do mundo em N+1 é casada com a de N de mesmo visual (comando, página, CLUT, UVs ou cor) que exige menos movimento em relação à câmera (até 8 px por quadro) e é desenhada no meio do caminho. Sem par, segue a câmera.
     - Personagens são montados com vários quads 0x2c (pedaços de sprite). Os pedaços de uma unidade são pacotes alocados em sequência com a mesma CLUT, e a unidade se move em bloco com o deslocamento em que a maioria dos pedaços concorda.
     - Na troca de quadro de animação (poucos pedaços casam), a unidade mantém a velocidade do quadro anterior. Sem isso, a centopeia parada reaproveita segmentos iguais deslocados (4,−15) e "pularia".
     - Filtro de textura igual ao nativo: no modo `stable`, só geometria rastreada pelo PGXP é filtrada; pedaços de sprite ficam com texels exatos (senão piscariam de nitidez a 60 Hz).
     - Rotação, zoom, cortes de câmera (|Δ| > 48) e outras telas ficam a 30 fps nativo. Virar de lado (sprite novo) não é interpolado.
     - Contadores em `mod_counters`: `saiyuki.fps60.*`.
     - Runtime: o caminho widescreen (`present_wide_fbo_impl` em `gpu_gl_renderer.c`) agora aceita o quadro intermediário. `present_seq` passou a capturar fora do replay, com `kind 2` = quadro intermediário.
     - Conferido com `present_seq` em 16:9 e 4:3: na rolagem da batalha os quadros alternam nativo/intermediário a cada 16,7 ms e o deslocamento cai de ~4 px a cada 33 ms para ~2 px a cada 16,7 ms.
     - Personagens conferidos com `present_seq`: Sanzo andando um tile (save 9 = menu Mover com o cursor no destino; confirme com X) sai a 60 fps, cada intermediário exatamente no meio. Unidades paradas só geram oscilações reais de 1 px.
     - Controles da batalha no port: Triângulo abre o menu de comando, X confirma.
   - **120/144 Hz (feito, depende do monitor):** o plugin registra `psx_presentation_gpu_set_display_rate(sy_prepare)`.
     - Depois do intermediário (α=0,5), o runtime pede imagens extras do mesmo par até o próximo nativo (α=1). Em 120 Hz é uma extra em α=0,75; em 144/240 Hz são mais.
     - `sy_prepare` redesenha o par publicado com cada triângulo em `N+1 − (1−α)·movimento`. O par fica guardado (triângulos, materiais, textura retida) até o próximo e só é usado se for o mesmo cujo intermediário foi mostrado.
     - O caminho widescreen intermediário (`gpu_gl_renderer.c`) agora também arma os extras.
     - Requisitos do runtime: `[video] render_thread` e `present_thread` ligados (launcher ou `PSX_RENDER_THREAD=1`/`PSX_PRESENT_THREAD=1`), monitor acima de 60 Hz e **sem pós-efeitos** (FXAA desliga os extras: `presentation_display_unobstructed`). Por isso o padrão continua 60 fps com FXAA HQ; quem tem 120 Hz liga os dois threads e desliga o FXAA no launcher.
     - Com render thread, o plugin sincroniza (`gl_renderer_render_thread_sync`) antes de retirar o intermediário anterior, para o present repetido não pegar o par errado.
     - Teste sem monitor rápido: `PSX_SAIYUKI_DISPLAY_FPS=120` força a taxa. Com os threads ligados e `{"cmd":"post_aa","mode":0}`, `render_thread` mostrou 64 extras armados e 46 entregues; `present_seq` mostrou `kind 1` (extra) entre o intermediário e o nativo, com o Sanzo no lugar certo. Num monitor de 60 Hz a maioria cai por vsync, então a fluidez real só dá para ver num monitor de 120 Hz.
   - Após mudar `mod_function_entry_funcs`, regere o C: `psxrecomp\recompiler\build\psxrecomp-game.exe --config game.toml` (≈7 s), depois `cmake --build build\quick`.
   - Teste: um build novo recusa savestates antigos; para testar só mudanças de host, use `PSX_X_STATE_ALLOW_PROFILE_MISMATCH=1`.
   - **Menu dentro do jogo com Mods (feito):** F10, Ctrl+L ou Select+L3 abre o menu (pausa o jogo).
     - O `recomp-ui` só oferecia esse menu a jogos multidisco; o plugin registra `psx_menu_set_provider(recomp_ui_psx_menu_provider())` no construtor (`SY_HAVE_MENU`).
     - Nova seção **Mods** (`recomp-ui/src/consoles/psx/psx_menu_provider.cpp`): uma chave por recurso instalado (os do Saiyuki e os do psxrecomp), lida de `launcher_game_info().mods` e gravada por `PsxMenuHost.mod_set` em `mods/state.toml`.
     - Recurso ligado/desligado vale da próxima sessão, então, se algo mudou, fechar o menu faz o reinício rápido (o mesmo de Render thread). Ligar e desligar de novo não reinicia.
     - Verificado: Bezel ligado pelo menu → `state.toml` gravado → fechar reiniciou o processo; desligar e fechar não reiniciou.
   - **HUD nas bordas (feito, recurso `hud` do pacote, ligado por padrão):** em tela larga, o painel de status vai para o canto direito e o menu de comando (Mover/Atacar/Magia/Espera) para o esquerdo. Antes, os dois ficavam presos na área 4:3 e cobriam inimigos no centro.
     - Na entrada do GsDrawOt, os pacotes de tela da lista principal (fora do GsOT do mundo) são agrupados por caixas que se tocam.
     - Grupo com pelo menos 40×24 px: se estiver à direita (x0 ≥ 128 e x1 ≥ 240), é ancorado na borda direita; se estiver à esquerda (x1 ≤ 192 e x0 ≤ 80), na esquerda. Isso usa `psx_mod_anchor_hud_primitive` (protegido por palavra e só ativo em tela larga).
     - Caixas centralizadas (diálogo), peças pequenas (marcador de turno, números de dano) e o mundo não mudam.
     - O quadro intermediário de 60 fps aplica o mesmo deslocamento (`s_hud_dx`).
     - Diagnóstico: `{"cmd":"mod_cmd","name":"sy_hud"}` lista os grupos do último quadro (`x0,y0,x1,y1:peças:borda`).
     - Verificado: save 8 (painel à direita), save 9 + Triângulo (menu à esquerda), save 5 (diálogo centralizado, não mexe) e, durante a caminhada do save 9, o painel ficou idêntico nos quadros nativo e intermediário.
   - **HUD em HD (feito, recursos `hud_hd` e `hud_smooth`, ligados por padrão; só no OpenGL):**
     - `hud_hd` liga o plugin `psx.hd-textures` com o pacote embutido `saiyuki.remaster/1.0.0/hud_pack`. São 29 imagens: 20 peças do atlas do HUD e 9 retratos pintados.
     - Gerador: `python -I tools/saiyuki_hudhd.py <pacote>`. Ele lê `<pacote>/dumps` (capturados com `DumpTexturePages: true`) e escreve `replacements/hud` com o mesmo nome do dump, porque a identidade é o hash da página.
       - Peças do atlas (`SPRITE.GRP`, reconhecidas pelos pixels): ampliadas 4x por máscaras suavizadas por índice de cor, com a paleta exata, STP e transparência preservados.
       - Siglas (LUTA…ARM, ALC, ÁREA…COND, LV/EXP/HP/MP): redesenhadas com a Bahnschrift Bold Condensed, com miolo, contorno e sombra nos índices originais.
       - Retratos (8bpp): Lanczos + nitidez.
     - Para cobrir mais telas: ligue "Capturar texturas" (ou `{"cmd":"hd_textures","dump":1}`), jogue, copie `dumps` para `SaiyukiRecomp/hud_hd/pack/dumps`, rode o gerador e copie `replacements/hud` para o `hud_pack`.
     - `hud_smooth`: o plugin marca cada pacote de tela (HUD, menus, diálogo) com `psx_mod_tag_smooth_primitive`. O renderizador OpenGL desenha esses pacotes com xBR em vez de pixels exatos. O quadro intermediário de 60 fps usa `filter = 3` nos mesmos pacotes.
       - Runtime: campo `smooth` em `WsPrimitiveRole`, `gpu_tag_smooth_primitive` + `gr_set_prim_smooth` (`gpu.c`), backend opcional `set_prim_smooth` (GL e render thread `RTH_SMOOTH`).
     - Texto escrito na hora (nomes, números, falas) não tem como receber imagem pronta. Ele fica com o xBR e a resolução interna.
     - Vulkan (Android) carrega o pacote, mas ainda não desenha substituições nem xBR.
   - **Cenário em HD (feito 2026-12-14, junto do `hud_hd`, que no menu passou a se chamar "Texturas em HD"):**
     - 176 texturas do cenário (chão, pedra, madeira, muros, telhados, árvores) ampliadas 4x com Real-ESRGAN (`realesrgan-x4plus`, ncnn-vulkan, em `D:\Sayuki\ext\realesrgan`). Ficam em `hud_pack/replacements/scenery`, com o mesmo nome do dump.
     - Gerador: `python -I tools/saiyuki_scenehd.py <saída> <dumps...> --exclude <hud_pack/replacements> --alpha-list SaiyukiRecomp/hud_hd/scenery_alpha.txt [--only-new]`.
       - Escolhe os dumps opacos (pelo menos 97% ocupados) e a folhagem listada em `scenery_alpha.txt`. Pula personagens, efeitos, HUD e texto.
       - Bordas: repete a textura quando ela emenda (chão), senão espelha. Depois devolve as cores originais em baixa frequência (a IA só acrescenta detalhe) e refaz o alfa (recorte suave, STP preservado).
     - Cobertura: só o que os saves alcançam (prólogo, templo, pedra, batalha 1). Para cobrir mais: jogue com "Capturar texturas" ligado, copie `hud_pack/dumps` para `SaiyukiRecomp/hud_hd/pack/dumps`, rode o gerador com `--only-new` e copie `replacements/scenery` para o pacote.
     - Verificado no PC (cerca de 40 mil desenhos substituídos por quadro em batalha, sem emendas visíveis) e no Odin (OpenGL ES).
     - Corrigido (2026-12-14): depois de carregar um savestate, a primeira letra do Texto em HD saía errada ("Oma" em vez de "Uma").
       - Causa: o registro de letras não era zerado ao carregar. O "O" de um save anterior, na mesma posição, passava na conferência contra o "U" (U = O sem o topo, mais de 80% da tinta igual).
       - `gpu_hd_textures_restage` agora zera o registro.
       - O arquivo lateral `.hdres` (versão 3) guarda as letras, inclusive em pacotes de formato DuckStation, que antes não gravavam nada. O texto do save volta em HD, idêntico ao original pixel a pixel.
       - Saves antigos voltam com o texto nativo, com a letra certa, até o diálogo avançar.
   - **Texto em HD (feito, recurso `text_hd`, ligado por padrão; precisa do `hud_hd` e do OpenGL):**
     - O jogo escreve o texto letra por letra na VRAM:
       - `0x80014D68(janela, índice)`: fonte 8x12 do diálogo, menus, nomes e descrições. Glifo em `0x80117E28 + índice*48`, com índice = código − 0x20. Posição em texels: `[j+76]*4 + [j+88] + [j+84]`, `y = [j+78] + [j+89] + [j+86]`. Tinta = cor+8; sombra = cor+3 nas cores 5–7, senão 11 (`0x80014B54`).
       - `0x80014CBC`: fonte 8x8 dos números e maiúsculas do HUD. Glifo em `0x80117218 + índice*32`; LoadImage alinhado em word, em `y+4`. Os nibbles 2/3 viram n+2k (`0x80014A90`).
       - As duas estão em `game.toml mod_function_entry_funcs`. Depois de mudar essa lista, regere o C com `psxrecomp-game.exe --config game.toml`.
     - O plugin `saiyuki.texthd` avisa cada letra ao runtime com `psx_mod_hd_glyph_define`/`psx_mod_hd_glyph_place`, novos em `mod_plugins.h` e implementados em `gpu_hd_textures.cpp`.
     - O compositor de substituições HD redesenha só as letras confirmadas na VRAM: apaga os texels originais da letra e pinta o desenho em escala 4 com a paleta do próprio draw. Letra apagada, sobrescrita ou vinda de savestate volta ao desenho original.
     - Desenhos: `tools/saiyuki_hdfont.py FONT.GRP SaiyukiRecomp/src/saiyuki_hdfont.h [--preview x.png]`.
       - 8x12: Segoe UI Semibold, na posição, linha de base e largura de cada letra original. Os acentos PT-BR saem do `CHARMAP`.
       - 8x8: Bahnschrift Bold, com miolo, sombra e contorno. Os símbolos próprios do jogo (setas, estrela, ×, kanji) continuam originais.
     - Texto que já estava na tela ao carregar um savestate fica com a letra original até o jogo redesenhá-lo.
   - **Iluminação (feito, recurso `lighting`, ligado por padrão, opção Intensidade 0–200%; só OpenGL):**
     - A câmera é ortográfica, então o PGXP não dá profundidade e a máscara 3D dos pós-efeitos ficava vazia.
     - O plugin `saiyuki.light` percorre a OT no `GsDrawOt` (junto com o `sy_hud_run`) e marca cada pacote do GsOT do mundo com `psx_mod_tag_lit_primitive`, novo em `mod_plugins.h`. No runtime ele usa o mesmo canal por pacote do `hud_smooth` (`gr_set_prim_smooth`, bit 1).
     - O renderizador GL põe esses lotes na máscara inteira: b3d = 2 e passada de marca 3, incluindo as réplicas do widescreen. HUD, menus e texto ficam fora.
     - Cadeia `saiyuki.remaster/1.0.0/lighting/lighting.pfx`, recurso `shaders`:
       - média local do cenário em 1/4 da resolução;
       - relevo das texturas com luz de cima/esquerda;
       - contraste local, que escurece frestas e cantos;
       - sol quente e sombras frias, saturação 1.12, brilho suave e vinheta.
       - A intensidade vai pelo uniform `u_amount` (`psx_host_set_post_uniform`), ao vivo pelo menu.
     - O plugin aplica a cadeia no primeiro quadro e repõe se ela for removida, até 8 tentativas. Isso substitui o `[video] post_shader`.
     - Custo medido: cerca de 0,3 fps (p95 igual).
     - Depuração: `{"cmd":"post_shader"}` agora responde `mask` (classify, src_valid, ok, lit_draws, lit_tagged).
   - **Android (em andamento):**
     - SDK/NDK em `D:\Sayuki\Android\sdk`, baixados de dl.google.com com SHA-1 conferido:
       - NDK r28c (`ndk\28.2.13676358`)
       - plataforma android-35
       - build-tools 35.0.1
       - platform-tools
       - cmdline-tools
     - Clang do NDK: `toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe --target=aarch64-linux-android26`.
     - Sondagem (`-fsyntax-only` em todos os fontes do runtime): 257 de 276 compilam para arm64. Os 19 restantes param no `SDL.h`, que precisa do SDL3 para Android.
     - O Android não tem `getcontext`/`swapcontext`. Por isso `psx_fiber.c` ganhou um backend arm64 próprio (troca de contexto em assembly, só registradores preservados pela AAPCS64). Ele compila limpo com o NDK, mas ainda não rodou em aparelho.
     - Renderizador: o OpenGL do runtime é de PC (23 shaders `#version 330`, `glGetTexImage`, `glMapBuffer`, `GL_BGRA`, blending de duas fontes). O caminho preferido no Android é o backend Vulkan, que a API de apresentação usada pelo 60 fps já suporta.
     - `D:\Sayuki\Android\vulkan_from_ndk` é um "SDK" mínimo com os headers e o `glslc` do NDK, usado para ativar o Vulkan no build do PC (`VULKAN_SDK`). O `build\quick` foi reconfigurado com ele e agora aceita `--renderer vulkan`.
       - Verificado em Vulkan (RTX 5070): o jogo renderiza certo, o 60 fps montou 60 quadros intermediários durante a caminhada do save 9 e a HUD ficou ancorada nas bordas.
       - Ainda não confirmado: se esses intermediários chegam à tela, porque `present_seq` não captura em Vulkan.
     - **Primeiro APK gerado:** `SaiyukiRecomp\android\out\SaiyukiRemaster.apk` (13 MB, arm64, Android 10+, assinatura v3 de depuração), gerado sem Gradle por `android\build_apk.sh`.
       - SDL3 3.4.10 foi compilado para Android, e o JDK 17 da Microsoft foi baixado com SHA-256 conferido.
       - Instalação: `android\install_android.ps1` instala o APK e copia o disco PT-BR via adb.
       - Detalhes, mudanças de código e limites: `SaiyukiRecomp\android\README.md`.
     - **Testado no AYN Odin 2 Portal** (Snapdragon 8 Gen 2): Vulkan em tela cheia, FMV, batalha com widescreen, HUD e fps60 a 60 quadros/s estáveis (CPU 38%); sair e voltar ao app funciona. Corrigidos no aparelho: tela nativa em retrato (imagem girada), retomada após segundo plano (tela preta), log no logcat.
     - **OpenGL ES (2026-12-14):** o Android passou a usar o renderizador OpenGL em ES 3.2. Com isso, HUD HD, texto HD e iluminação funcionam no aparelho (~59,6 fps na batalha). Detalhes em `SaiyukiRecomp\android\README.md`. No PC, `PSX_GL_ES=1` testa o mesmo caminho.
   - **Widescreen conferido (2026-12-14):** logos e abertura (FMV) e título em 4:3 com barras; eventos (prólogo, templo, pedra) e batalha em 16:9 e 21:9. HUD presa às bordas e diálogo sem esticar. Falta o mapa-múndi, que só aparece depois da primeira batalha.
4. **Distribuição** (`D:\Sayuki\dist`, nada de dados do jogo nem BIOS da Sony):
   - `patch\` e `Saiyuki-PTBR-patch.zip`: PPF 3.0 da tradução, de 2,6 MB, gerado por `tools/saiyuki_ppf.py make` e conferido com `apply`. Base SHA-1 `c945fb36…` (a mesma de `game.toml known_sha1`); resultado SHA-1 `dbd137e0…`.
   - `SaiyukiRemaster-PC\` e `.zip`: o exe, as DLLs, `game.toml` com disco `disc/… (PT-BR).cue`, assets, OpenBIOS, mods e um `LEIA-ME.txt`.
     - O `mods/state.toml` desliga a gravação de diagnóstico e de replay.
     - O exe contém o código do jogo recompilado: é para uso próprio, não para publicar.
   - `SaiyukiRemaster.apk`: build atual do Android.
   - Pendências: o mapa-múndi em widescreen e uma revisão de texto jogando do começo ao fim. A tradução também pode ir num pacote como sobreposição de arquivos do disco (`MOD_PACKAGES.md`, `target.disc_files`).

## Glossário (PT-BR)
Lady X → Senhora X · Guardian → Guardião · Devil → Demônio · Were → Were · the Pit → o Abismo · Demon Eight → Oito Demônios · Buddha → Buda · Thunder Temple → Templo do Trovão · Golden Temple → Templo Dourado · India → Índia · staff → cajado · spell → encanto · Cowface → Cara de Boi · Old Man Nyoi → Velho Nyoi · Master Gojo → Mestre Gojo · Dragon King → Rei Dragão · Eastern Sea → Mar do Leste · Mire River → Rio do Lodo · Chin Lodge → Refúgio Chin · Cherry Plains → Planícies das Cerejeiras · Firetop → Pico de Fogo · Storm Mountain → Montanha da Tempestade · Port Town → Cidade Portuária · gold → moedas · comandos de menu: Summon → Invocar, Use → Usar, Guests → Convidados, Were Form → Forma Were (Werechange não muda) · Guardiões: Luna, Cavaleiro, Mãe, Tolo, Guerreiro. Mist Mountain → Montanha da Névoa · Lucky Temple → Templo da Sorte · Infidel City → Cidade Infiel · Helmet Peak → Pico do Elmo · Dragon Cliff → Penhasco do Dragão · Cloud Mountain → Montanha das Nuvens · Ice Peak → Pico de Gelo · Wing Rise → Subida da Asa · Puppet's Peak → Pico do Fantoche · Flower Mountain → Montanha das Flores · Mandara → Mandala · Emperor (Guardião) → Imperador · Aikanki Group/Gang → Grupo/Bando Aikanki · Elder Homei → Ancião Homei · spell (descrições) → encanto; Spell (menu) → Magia · War/Spell ability → força de luta/força mágica · elementos: Vida, Fogo, Terra, Ouro, Água · charm/numb/stone/silence → encanto/paralisia/petrificação/silêncio · Load → Abrir · Post → Posto · Chemist → Boticário · Star Ore (item) não muda · Lugares: Monkey Rock → Rocha do Macaco · Mt. Darkwind → Monte Vento Negro · Hawk Isle → Ilha do Falcão · Grace Spring → Fonte da Graça · Moon Hill → Colina da Lua · Plateau Mountain → Montanha do Planalto · Windy Peak → Pico do Vento · Inns Town → Cidade das Estalagens · Infinity Mountain → Serra/Monte do Infinito · Deadman Gorge → Desfiladeiro do Morto · Pine City → Cidade dos Pinheiros · Frontier City → Cidade da Fronteira · Star Cave → Caverna Estelar · Stone Mountain → Montanha de Pedra · Midnight Tor → Penhasco da Meia-Noite · Cart Plains → Planícies da Carroça · Wing Mountain → Montanha da Asa · Heaven's Door → Porta do Céu · Shepherds Hill → Colina do Pastor · Lotus Cave → Caverna do Lótus · Tiger Cave → Caverna do Tigre · Dream Mirror → Espelho dos Sonhos (Kucha, Turfan, Biku, Ukei, Kosha, Cherchen, Kannaoj não mudam). Nomes próprios não mudam (Sanzo, Goku, Hakkai, Ryorin, Gojo, Kikka, Taurus, Tessen, Asura, Deva, Mahoraga, Nagini, Garda, Apsara, Yaksa, Vala…). **Gêneros**: Deva é homem; Nagini, Garda, Apsara e Tessen são mulheres.

### Menu do jogo (F10) em PT-BR (2026-12-14)
- `recomp-ui/src/common/launcher_i18n_ptbr.inc`: tabela PT-BR. Cobre seções, opções, valores e avisos do menu, e os nomes e descrições dos mods embutidos.
- `launcher_i18n_text_into` traduz também as descrições com a frase de reinício anexada (linhas de Mods).
- `runtime_ui_imgui.cpp` passa todo texto do menu pela tabela. O idioma vem do `CMakeLists.txt` do projeto (`recomp_target_launcher_language(psx-runtime "pt-BR")`).
- Launcher do PC também traduzido (239 entradas a mais). Ficaram de fora só 6 textos montados por concatenação no código.

### Idiomas, tema e guias (2026-12-14)
- **Idioma em tempo de execução:** F10 → Sistema → Idioma (Português (BR) / English / Español). Troca na hora e grava `ui_language.txt` ao lado do `settings.toml`. A variável `RECOMP_UI_LANGUAGE` tem prioridade; sem arquivo, vale o padrão do build (pt-BR).
  - `launcher_i18n.cpp`: `launcher_i18n_load/set_language/normalize`. Tabelas em `launcher_i18n_ptbr.inc`, `launcher_i18n_es.inc` (mesmas 386 chaves) e `launcher_i18n_en.inc`. A tabela EN traduz para inglês os textos em PT dos mods do Saiyuki.
  - `main.cpp` chama `launcher_i18n_load(exe_dir/"ui_language.txt")`. `psx_menu_provider.cpp` tem a linha `system.language`.
- **Tema no estilo do jogo:** `SaiyukiRecomp/launcher_assets/theme.ini` (painéis navy, molduras e seleção douradas, texto creme). O `CMakeLists.txt` copia o arquivo para `assets/theme_game.ini`, que o runtime carrega também com `--no-launcher`. O APK leva o mesmo arquivo.
- A fonte do menu não tem "→"; por isso a descrição do 60 FPS agora diz "de 30 para 60 fps".
- **Guias:** `dist/SaiyukiRemaster-PC` (LEIA-ME / README-EN / LEEME-ES), `dist/patch` (idem) e `dist/Android-*.txt`.
- Testado no PC (PT, EN e ES, inclusive a página de Mods) e no Odin (tema, troca para inglês e arquivo gravado).
- Testado no PC: todas as seções aparecem em português, com acentos. Mesmo código no APK.
- Android: o reinício rápido do menu agora funciona; detalhes em `SaiyukiRecomp/android/README.md`.
