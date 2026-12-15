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

/* Pasta onde fica o disco traduzido: {data}/disc quando o RecompLauncher passa
 * RECOMPLAUNCHER_DATA (o que o jogo gera fica lá, e sobrevive às atualizações);
 * senão disc/ ao lado do exe. 0 quando não há nenhuma (Android). */
static int disc_dir(char* out, size_t cap) {
    const char* data = SDL_getenv("RECOMPLAUNCHER_DATA");
    const char* base = SDL_GetBasePath();
    size_t n;
#ifdef __ANDROID__
    data = NULL;
    base = NULL;
#endif
    if (data && data[0]) {
        n = strlen(data);
        SDL_snprintf(out, cap, "%s%sdisc", data,
                     (data[n - 1] == '/' || data[n - 1] == '\\') ? "" : "/");
    } else if (base && base[0]) {
        SDL_snprintf(out, cap, "%sdisc", base);
    } else {
        out[0] = 0;
        return 0;
    }
    SDL_CreateDirectory(out);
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
    if (!disc_dir(dir, sizeof dir) || !dir_writable(dir)) dir_of(bin, dir, sizeof dir);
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

/* ---- --prepare-disc: a etapa de preparação do RecompLauncher ----------------
 *
 *   Saiyuki_-_Journey_West.exe --prepare-disc [--disc=<.bin ou .cue>]
 *
 * Sem janela. Traduz o disco escolhido para disc_dir() e imprime linhas
 * "progress 0.40 Texto" na saída padrão. Disco já traduzido lá: "Already built",
 * sem precisar do original. Disco errado: "wrong-input game <motivo>".
 * Códigos: 0 pronto; 2 falta o disco; 3 disco errado; 4 erro de arquivo. */

static int g_prep_last = -1;

static void prep_say(double frac, const char* text) {
    printf("progress %.2f %s\n", frac, text);
    fflush(stdout);
}

static int prep_progress(void* c, int pm) {
    (void)c;
    if (pm / 20 != g_prep_last) {               /* uma linha a cada 2% */
        g_prep_last = pm / 20;
        prep_say(0.05 + 0.9 * (pm / 1000.0), "Aplicando a tradução PT-BR");
    }
    return 0;
}

static int prep_fail(int code, const char* line) {
    printf("%s\n", line);
    fflush(stdout);
    return code;
}

int psx_title_command(int argc, char** argv) {
    char dir[SY_PATH], bin[SY_PATH], out_bin[SY_PATH], out_cue[SY_PATH], tmp[SY_PATH];
    const char* disc = NULL;
    int i, prepare = 0;
    Uint8* ppf;
    size_t ppf_len;
    SDL_IOStream *src, *dst;
    SyIo io;
    SyResult res;

    for (i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--prepare-disc") == 0) prepare = 1;
        else if (strncmp(argv[i], "--disc=", 7) == 0) disc = argv[i] + 7;
        else if (strcmp(argv[i], "--disc") == 0 && i + 1 < argc) disc = argv[++i];
    }
    if (!prepare) return -1;

    if (!disc_dir(dir, sizeof dir) || !dir_writable(dir))
        return prep_fail(4, "Não foi possível gravar na pasta do jogo.");
    SDL_snprintf(out_bin, sizeof out_bin, "%s/%s", dir, SY_PTBR_BIN);
    SDL_snprintf(out_cue, sizeof out_cue, "%s/%s", dir, SY_PTBR_CUE);

    if (file_size(out_bin) == (Sint64)SY_DISC_SIZE) {
        if (file_size(out_cue) <= 0 && !write_cue(out_cue))
            return prep_fail(4, "Não foi possível gravar o .cue do disco traduzido.");
        printf("progress 1 Already built\n");
        fflush(stdout);
        return 0;
    }
    if (!disc || !disc[0])
        return prep_fail(2, "Escolha o seu disco de Saiyuki: Journey West (USA).");

    if (ends_with_ci(disc, ".cue")) {
        if (!bin_of_cue(disc, bin, sizeof bin))
            return prep_fail(3, "wrong-input game Este .cue não aponta para um .bin. Escolha o .bin do jogo.");
    } else {
        SDL_strlcpy(bin, disc, sizeof bin);
    }
    if (file_size(bin) != (Sint64)SY_DISC_SIZE)
        return prep_fail(3, "wrong-input game Não é o .bin de Saiyuki: Journey West (USA): o tamanho não bate. Escolha o disco de 498 MB.");
    if (!load_ppf(&ppf, &ppf_len))
        return prep_fail(4, "O arquivo da tradução (assets/ptbr.ppf) não está na pasta do jogo. Instale o jogo de novo.");

    prep_say(0.02, "Conferindo o disco");
    SDL_snprintf(tmp, sizeof tmp, "%s.tmp", out_bin);
    SDL_RemovePath(tmp);                         /* sobra de uma vez cancelada */
    src = SDL_IOFromFile(bin, "rb");
    dst = src ? SDL_IOFromFile(tmp, "wb") : NULL;
    if (!src || !dst) {
        if (src) SDL_CloseIO(src);
        SDL_free(ppf);
        return prep_fail(4, src ? "Não foi possível gravar o disco traduzido. Veja se há 500 MB livres."
                                : "Não foi possível abrir o disco escolhido.");
    }
    io.read = io_read; io.write = io_write; io.progress = prep_progress;
    io.in_ctx = src; io.out_ctx = dst; io.progress_ctx = NULL;
    res = sy_ptbr_apply(ppf, ppf_len, SY_DISC_SIZE, &io);
    SDL_free(ppf);
    SDL_CloseIO(src);
    if (!SDL_CloseIO(dst) && (res == SY_OK || res == SY_ALREADY_PTBR)) res = SY_WRITE_ERROR;
    if (res != SY_OK && res != SY_ALREADY_PTBR) {
        SDL_RemovePath(tmp);
        switch (res) {
        case SY_WRONG_DISC:
            return prep_fail(3, "wrong-input game Este disco não é o Saiyuki: Journey West (USA) original (SLUS-01381) ou está danificado.");
        case SY_WRITE_ERROR:
            return prep_fail(4, "Não foi possível gravar o disco traduzido. Veja se há 500 MB livres.");
        case SY_READ_ERROR:
            return prep_fail(4, "Não foi possível ler o disco escolhido.");
        default:
            printf("A tradução não foi aplicada (código %d).\n", (int)res);
            fflush(stdout);
            return 4;
        }
    }
    if (!SDL_RenamePath(tmp, out_bin) || !write_cue(out_cue)) {
        SDL_RemovePath(tmp);
        return prep_fail(4, "Não foi possível gravar o disco traduzido.");
    }
    prep_say(1, "Disco traduzido para PT-BR");
    return 0;
}
