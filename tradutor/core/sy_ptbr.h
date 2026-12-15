/* Saiyuki: Journey West — aplica a tradução PT-BR (PPF 3.0) num disco original.
 *
 * Uma passada só: lê o .bin original, aplica os registros do PPF no caminho,
 * grava o resultado e calcula o SHA-1 da entrada e da saída. No fim confere os
 * dois contra os discos conhecidos; se algo não bater, o chamador apaga a saída.
 * Sem dependências além da libc; a E/S vem por callbacks (arquivos largos no
 * Windows, FILE* no runtime). */
#ifndef SY_PTBR_H
#define SY_PTBR_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define SY_DISC_SIZE 522226320ull
#define SY_SHA1_USA  "c945fb365b6e1407ce681d2fae64c6a29f4cb61c"
#define SY_SHA1_PTBR "dbd137e0c9c7c143c08abc1e68bc9b3ed9194647"
#define SY_PTBR_BIN  "Saiyuki - Journey West (PT-BR).bin"
#define SY_PTBR_CUE  "Saiyuki - Journey West (PT-BR).cue"

typedef enum {
    SY_OK = 0,          /* traduzido e conferido */
    SY_ALREADY_PTBR,    /* a entrada já é o disco traduzido */
    SY_WRONG_SIZE,      /* não é o .bin do Saiyuki (USA) — tamanho diferente */
    SY_WRONG_DISC,      /* tamanho certo, conteúdo diferente (outra versão ou dump ruim) */
    SY_BAD_PATCH,       /* PPF corrompido */
    SY_READ_ERROR,
    SY_WRITE_ERROR,     /* inclui disco cheio */
    SY_CANCELLED,
    SY_RESULT_MISMATCH  /* resultado diferente do esperado */
} SyResult;

typedef struct {
    /* lê até n bytes; devolve o que leu (0 = fim), <0 = erro */
    long long (*read)(void* ctx, void* buf, size_t n);
    /* grava n bytes; devolve 0 se ok */
    int (*write)(void* ctx, const void* buf, size_t n);
    /* progresso 0..1000; devolve != 0 para cancelar */
    int (*progress)(void* ctx, int permille);
    void* in_ctx;
    void* out_ctx;
    void* progress_ctx;
} SyIo;

/* Aplica o PPF (bytes inteiros do arquivo .ppf) lendo `in_size` bytes da entrada. */
SyResult sy_ptbr_apply(const uint8_t* ppf, size_t ppf_len, unsigned long long in_size, const SyIo* io);

/* Conteúdo do .cue para o .bin traduzido (CRLF). */
const char* sy_ptbr_cue_text(void);

/* SHA-1 simples, usado também para conferir um disco já traduzido. */
typedef struct { uint32_t h[5]; uint64_t len; uint8_t buf[64]; size_t n; } SySha1;
void sy_sha1_init(SySha1* s);
void sy_sha1_update(SySha1* s, const void* data, size_t n);
void sy_sha1_hex(SySha1* s, char out[41]);

#ifdef __cplusplus
}
#endif
#endif
