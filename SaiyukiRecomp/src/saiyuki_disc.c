/* Saiyuki Remaster — tradução automática do disco.
 *
 * O exe recompilado tem o código traduzido e só roda com o disco PT-BR. Quando o
 * jogador escolhe o disco original (USA) no launcher, na linha de comando ou no
 * seletor, o runtime chama psx_title_prepare_disc(): aqui o patch da tradução
 * (assets/ptbr.ppf) é aplicado uma vez e o caminho passa a ser o .cue PT-BR.
 * O original não é alterado. Mesma rotina do tradutor (tradutor/core). */
#include <SDL3/SDL.h>
#include <stdio.h>
#include <string.h>

#include "../../tradutor/core/sy_ptbr.c"

#define SY_PATH 4096

static int ends_with_ci(const char* s, const char* ext) {
    size_t a = strlen(s), b = strlen(ext);
    return a >= b && SDL_strcasecmp(s + a - b, ext) == 0;
}

static void dir_of(const char* path, char* out, size_t cap) {
    const char* a = strrchr(path, '/');
    const char* b = strrchr(path, '\\');
    const char* cut = a > b ? a : b;
    size_t n = cut ? (size_t)(cut - path) : 0;
    if (n >= cap) n = cap - 1;
    memcpy(out, path, n);
    out[n] = 0;
    if (!n) SDL_strlcpy(out, ".", cap);
}

static const char* base_of(const char* path) {
    const char* a = strrchr(path, '/');
    const char* b = strrchr(path, '\\');
    const char* cut = a > b ? a : b;
    return cut ? cut + 1 : path;
}

static Sint64 file_size(const char* path) {
    SDL_PathInfo info;
    if (!SDL_GetPathInfo(path, &info) || info.type != SDL_PATHTYPE_FILE) return -1;
    return (Sint64)info.size;
}

/* .cue -> .bin do primeiro FILE "..." (relativo à pasta do .cue). */
static int bin_of_cue(const char* cue, char* out, size_t cap) {
    size_t len = 0;
    char* text = (char*)SDL_LoadFile(cue, &len);
    char *p, *q;
    char dir[SY_PATH];
    int ok = 0;
    if (!text) return 0;
    p = strstr(text, "FILE \"");
    if (p && (q = strchr(p + 6, '"')) != NULL) {
        *q = 0;
        dir_of(cue, dir, sizeof dir);
        SDL_snprintf(out, cap, "%s/%s", dir, p + 6);
        ok = 1;
    }
    SDL_free(text);
    return ok;
}

static int dir_writable(const char* dir) {
    char probe[SY_PATH];
    SDL_IOStream* io;
    SDL_snprintf(probe, sizeof probe, "%s/.saiyuki_ptbr_test", dir);
    io = SDL_IOFromFile(probe, "wb");
    if (!io) return 0;
    SDL_CloseIO(io);
    SDL_RemovePath(probe);
    return 1;
}

static long long io_read(void* c, void* b, size_t n) { return (long long)SDL_ReadIO((SDL_IOStream*)c, b, n); }
static int io_write(void* c, const void* b, size_t n) { return SDL_WriteIO((SDL_IOStream*)c, b, n) == n ? 0 : 1; }
static int io_progress(void* c, int pm) {
    (void)c;
    /* Mantém a janela do launcher respondendo enquanto grava (~meio segundo a cada 5%). */
    if (pm % 50 == 0) SDL_PumpEvents();
    return 0;
}

static int load_ppf(Uint8** data, size_t* len) {
    const char* base = SDL_GetBasePath();
    char path[SY_PATH];
    SDL_snprintf(path, sizeof path, "%sassets/ptbr.ppf", base ? base : "");
    *data = (Uint8*)SDL_LoadFile(path, len);
    return *data != NULL;
}

static int write_cue(const char* path) {
    const char* text = sy_ptbr_cue_text();
    SDL_IOStream* io = SDL_IOFromFile(path, "wb");
    int ok;
    if (!io) return 0;
    ok = SDL_WriteIO(io, text, strlen(text)) == strlen(text);
    return SDL_CloseIO(io) && ok;
}

/* Devolve 1 e o .cue PT-BR em `out` quando o disco escolhido é (ou tem ao lado)
 * a versão traduzida; 0 para deixar o caminho como está. */
int psx_title_prepare_disc(const char* in, char* out, size_t cap) {
    static char last_in[SY_PATH], last_out[SY_PATH];
    char bin[SY_PATH], dir[SY_PATH], out_bin[SY_PATH], out_cue[SY_PATH], tmp[SY_PATH];
    const char* base;
    Uint8* ppf;
    size_t ppf_len;
    SDL_IOStream *src, *dst;
    SyIo io;
    SyResult res;

    if (!in || !in[0] || !out || !cap) return 0;
    if (last_in[0] && strcmp(in, last_in) == 0) {          /* já resolvido nesta sessão */
        if (!last_out[0]) return 0;
        SDL_strlcpy(out, last_out, cap);
        return 1;
    }
    if (ends_with_ci(in, ".cue")) {
        if (!bin_of_cue(in, bin, sizeof bin)) return 0;
    } else if (ends_with_ci(in, ".bin")) {
        SDL_strlcpy(bin, in, sizeof bin);
    } else {
        return 0;
    }
    if (SDL_strcasecmp(base_of(bin), SY_PTBR_BIN) == 0) return 0;   /* já é o traduzido */
    if (file_size(bin) != (Sint64)SY_DISC_SIZE) return 0;

    /* Destino: a pasta disc/ ao lado do exe (onde o game.toml procura); se não
     * der para gravar lá, a pasta do disco escolhido. */
    base = SDL_GetBasePath();
#ifdef __ANDROID__
    base = NULL;
#endif
    dir[0] = 0;
    if (base && base[0]) {
        SDL_snprintf(dir, sizeof dir, "%sdisc", base);
        SDL_CreateDirectory(dir);
        if (!dir_writable(dir)) dir[0] = 0;
    }
    if (!dir[0]) dir_of(bin, dir, sizeof dir);
    SDL_snprintf(out_bin, sizeof out_bin, "%s/%s", dir, SY_PTBR_BIN);
    SDL_snprintf(out_cue, sizeof out_cue, "%s/%s", dir, SY_PTBR_CUE);
    SDL_strlcpy(last_in, in, sizeof last_in);
    last_out[0] = 0;

    /* Já traduzido antes: só garante o .cue. */
    if (file_size(out_bin) == (Sint64)SY_DISC_SIZE) {
        if (file_size(out_cue) <= 0 && !write_cue(out_cue)) return 0;
        SDL_strlcpy(last_out, out_cue, sizeof last_out);
        SDL_strlcpy(out, out_cue, cap);
        return 1;
    }

    if (!load_ppf(&ppf, &ppf_len)) {
        SDL_Log("saiyuki: assets/ptbr.ppf não encontrado; disco sem traduzir");
        return 0;
    }
    SDL_snprintf(tmp, sizeof tmp, "%s.tmp", out_bin);
    src = SDL_IOFromFile(bin, "rb");
    dst = src ? SDL_IOFromFile(tmp, "wb") : NULL;
    if (!src || !dst) {
        if (src) SDL_CloseIO(src);
        SDL_free(ppf);
        return 0;
    }
    SDL_Log("saiyuki: aplicando a tradução PT-BR em %s", bin);
    io.read = io_read; io.write = io_write; io.progress = io_progress;
    io.in_ctx = src; io.out_ctx = dst; io.progress_ctx = NULL;
    res = sy_ptbr_apply(ppf, ppf_len, SY_DISC_SIZE, &io);
    SDL_free(ppf);
    SDL_CloseIO(src);
    if (!SDL_CloseIO(dst) && res == SY_OK) res = SY_WRITE_ERROR;
    if (res != SY_OK || !SDL_RenamePath(tmp, out_bin) || !write_cue(out_cue)) {
        SDL_RemovePath(tmp);
        SDL_Log("saiyuki: tradução não aplicada (código %d)", (int)res);
        return 0;
    }
    SDL_Log("saiyuki: disco traduzido em %s", out_bin);
    SDL_strlcpy(last_out, out_cue, sizeof last_out);
    SDL_strlcpy(out, out_cue, cap);
    return 1;
}
