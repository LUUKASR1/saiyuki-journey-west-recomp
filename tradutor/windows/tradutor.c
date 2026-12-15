/* Saiyuki: Journey West — Tradutor PT-BR para Windows.
 *
 * Janela única: o jogador clica em "Escolher o jogo" (ou arrasta o .bin/.cue),
 * o programa confere o disco, aplica o patch embutido (RCDATA) e grava
 * "Saiyuki - Journey West (PT-BR).bin/.cue" na mesma pasta. Textos em PT, EN
 * ou ES conforme o idioma do Windows. Não contém nada do jogo, só o patch. */
#define WIN32_LEAN_AND_MEAN
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#include <windows.h>
#include <commdlg.h>
#include <shellapi.h>
#include <shlobj.h>
#include <stdio.h>
#include <wchar.h>

#include "sy_ptbr.h"

#define IDI_APP 1
#define IDR_PPF 2
#define ID_PICK 100
#define ID_OPEN 101
#define WM_SY_PROGRESS (WM_APP + 1)
#define WM_SY_DONE (WM_APP + 2)

/* cores do tema do jogo (as mesmas do menu) */
#define C_NAVY RGB(14, 21, 52)
#define C_PANEL RGB(24, 33, 74)
#define C_GOLD RGB(201, 162, 74)
#define C_GOLD_HI RGB(246, 220, 142)
#define C_TEXT RGB(244, 236, 216)
#define C_DIM RGB(170, 170, 190)
#define C_BAD RGB(240, 120, 100)
#define C_GOOD RGB(150, 220, 140)

enum { L_PT, L_EN, L_ES };
static int g_lang = L_EN;

enum {
    TX_WINDOW, TX_TITLE, TX_SUB, TX_HINT, TX_PICK, TX_PICK_AGAIN, TX_WORKING, TX_OK, TX_OPEN,
    TX_FILTER, TX_SAVE_TITLE, TX_ERR_SIZE, TX_ERR_DISC, TX_ALREADY, TX_ERR_PATCH, TX_ERR_READ,
    TX_ERR_WRITE, TX_ERR_RESULT, TX_ERR_SPACE, TX_ERR_FORMAT, TX_ERR_CUE, TX_CANCELLED, TX_COUNT
};

static const wchar_t* const STR[3][TX_COUNT] = {
    { /* Português */
        L"Saiyuki PT-BR \x2014 Tradutor",
        L"Saiyuki: Journey West",
        L"Tradução para português do Brasil",
        L"Clique no botão e escolha o arquivo .bin (ou .cue) do seu jogo, "
        L"ou arraste o arquivo para esta janela. O original não é alterado.",
        L"Escolher o jogo\x2026",
        L"Traduzir outro arquivo\x2026",
        L"Traduzindo\x2026 não feche esta janela.",
        L"Pronto! O jogo traduzido foi salvo em:\n%ls\n\nAbra o arquivo .cue no seu emulador de PS1 ou no Saiyuki Remaster.",
        L"Abrir pasta",
        L"Disco do PS1 (*.bin; *.cue)",
        L"Onde salvar o jogo traduzido?",
        L"Este arquivo não é o Saiyuki: Journey West (USA). Escolha o .bin do jogo (cerca de 498 MB).",
        L"Este .bin tem o tamanho certo, mas não é a versão esperada (USA, SLUS-01381) ou está danificado.",
        L"Este disco já está traduzido. É só jogar!",
        L"O patch embutido está danificado. Baixe o tradutor de novo.",
        L"Não foi possível ler o arquivo escolhido.",
        L"Não foi possível gravar o jogo traduzido nesta pasta.",
        L"O resultado não conferiu. Tente de novo; se repetir, o seu .bin pode estar danificado.",
        L"Falta espaço: são necessários cerca de 500 MB livres nesta unidade.",
        L"Esse formato não é aceito. O tradutor precisa do jogo em .bin/.cue (extraia o .zip/.7z/.rar primeiro).",
        L"Não encontrei o .bin indicado dentro deste .cue. Escolha o .bin diretamente.",
        L"Cancelado.",
    },
    { /* English */
        L"Saiyuki PT-BR \x2014 Translator",
        L"Saiyuki: Journey West",
        L"Brazilian Portuguese translation",
        L"Click the button and pick your game's .bin (or .cue) file, "
        L"or drag the file onto this window. The original is not changed.",
        L"Choose the game\x2026",
        L"Translate another file\x2026",
        L"Translating\x2026 don't close this window.",
        L"Done! The translated game was saved to:\n%ls\n\nOpen the .cue file in your PS1 emulator or in Saiyuki Remaster.",
        L"Open folder",
        L"PS1 disc (*.bin; *.cue)",
        L"Where should the translated game be saved?",
        L"This file is not Saiyuki: Journey West (USA). Pick the game's .bin (about 498 MB).",
        L"This .bin has the right size but is not the expected version (USA, SLUS-01381), or it is damaged.",
        L"This disc is already translated. Just play!",
        L"The built-in patch is damaged. Download the translator again.",
        L"Could not read the chosen file.",
        L"Could not write the translated game to this folder.",
        L"The result did not match. Try again; if it repeats, your .bin may be damaged.",
        L"Not enough space: about 500 MB free is needed on this drive.",
        L"This format is not supported. The translator needs the game as .bin/.cue (extract the .zip/.7z/.rar first).",
        L"The .bin named in this .cue was not found. Pick the .bin directly.",
        L"Cancelled.",
    },
    { /* Español */
        L"Saiyuki PT-BR \x2014 Traductor",
        L"Saiyuki: Journey West",
        L"Traducción al portugués de Brasil",
        L"Haz clic en el botón y elige el archivo .bin (o .cue) de tu juego, "
        L"o arrastra el archivo a esta ventana. El original no se modifica.",
        L"Elegir el juego\x2026",
        L"Traducir otro archivo\x2026",
        L"Traduciendo\x2026 no cierres esta ventana.",
        L"¡Listo! El juego traducido se guardó en:\n%ls\n\nAbre el archivo .cue en tu emulador de PS1 o en Saiyuki Remaster.",
        L"Abrir carpeta",
        L"Disco de PS1 (*.bin; *.cue)",
        L"¿Dónde guardar el juego traducido?",
        L"Este archivo no es Saiyuki: Journey West (USA). Elige el .bin del juego (unos 498 MB).",
        L"Este .bin tiene el tamaño correcto, pero no es la versión esperada (USA, SLUS-01381) o está dañado.",
        L"Este disco ya está traducido. ¡Solo juega!",
        L"El parche incluido está dañado. Descarga el traductor de nuevo.",
        L"No se pudo leer el archivo elegido.",
        L"No se pudo guardar el juego traducido en esta carpeta.",
        L"El resultado no coincide. Inténtalo de nuevo; si se repite, tu .bin puede estar dañado.",
        L"Falta espacio: se necesitan unos 500 MB libres en esta unidad.",
        L"Ese formato no es compatible. El traductor necesita el juego en .bin/.cue (extrae el .zip/.7z/.rar primero).",
        L"No se encontró el .bin indicado en este .cue. Elige el .bin directamente.",
        L"Cancelado.",
    },
};
#define T(id) STR[g_lang][id]

static HWND g_wnd, g_pick, g_open;
static HFONT g_font_title, g_font_sub, g_font_body, g_font_button;
static HICON g_icon_big;
static int g_dpi = 96;
static volatile LONG g_busy;
static int g_progress = -1;              /* -1 = sem barra */
static wchar_t g_status[2048];
static COLORREF g_status_color = C_TEXT;
static wchar_t g_out_bin[MAX_PATH * 2];

static int S(int v) { return MulDiv(v, g_dpi, 96); }

static void set_status(const wchar_t* text, COLORREF color) {
    lstrcpynW(g_status, text, (int)(sizeof g_status / sizeof g_status[0]));
    g_status_color = color;
    InvalidateRect(g_wnd, NULL, FALSE);
}

/* ---- trabalho em segundo plano ------------------------------------------ */
typedef struct { HANDLE in, out; } Files;

static long long rd(void* c, void* b, size_t n) {
    DWORD got = 0;
    if (!ReadFile(((Files*)c)->in, b, (DWORD)n, &got, NULL)) return -1;
    return got;
}
static int wr(void* c, const void* b, size_t n) {
    DWORD put = 0;
    return WriteFile(((Files*)c)->out, b, (DWORD)n, &put, NULL) && put == n ? 0 : 1;
}
static int prog(void* c, int pm) {
    (void)c;
    PostMessageW(g_wnd, WM_SY_PROGRESS, (WPARAM)pm, 0);
    return 0;
}

typedef struct { wchar_t in[MAX_PATH * 2]; wchar_t out_dir[MAX_PATH * 2]; } Job;

static int load_ppf(const uint8_t** data, size_t* len) {
    HRSRC r = FindResourceW(NULL, MAKEINTRESOURCEW(IDR_PPF), MAKEINTRESOURCEW(10) /* RT_RCDATA */);
    HGLOBAL g = r ? LoadResource(NULL, r) : NULL;
    if (!g) return 0;
    *data = (const uint8_t*)LockResource(g);
    *len = SizeofResource(NULL, r);
    return *data != NULL;
}

/* resultado: código SyResult ou >= 100 para erros do próprio app */
enum { E_SPACE = 100, E_OPEN_OUT };

static DWORD WINAPI worker(LPVOID arg) {
    Job* job = (Job*)arg;
    const uint8_t* ppf;
    size_t ppf_len;
    Files f;
    LARGE_INTEGER size;
    ULARGE_INTEGER free_bytes;
    wchar_t tmp[MAX_PATH * 2], cue[MAX_PATH * 2];
    int res;

    swprintf(g_out_bin, MAX_PATH * 2, L"%ls\\%hs", job->out_dir, SY_PTBR_BIN);
    swprintf(tmp, MAX_PATH * 2, L"%ls.tmp", g_out_bin);
    swprintf(cue, MAX_PATH * 2, L"%ls\\%hs", job->out_dir, SY_PTBR_CUE);

    f.in = CreateFileW(job->in, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_FLAG_SEQUENTIAL_SCAN, NULL);
    if (f.in == INVALID_HANDLE_VALUE) { res = SY_READ_ERROR; goto out; }
    GetFileSizeEx(f.in, &size);
    if ((unsigned long long)size.QuadPart != SY_DISC_SIZE) { CloseHandle(f.in); res = SY_WRONG_SIZE; goto out; }
    if (GetDiskFreeSpaceExW(job->out_dir, &free_bytes, NULL, NULL) && free_bytes.QuadPart < SY_DISC_SIZE + (1u << 20)) {
        CloseHandle(f.in); res = E_SPACE; goto out;
    }
    f.out = CreateFileW(tmp, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_FLAG_SEQUENTIAL_SCAN, NULL);
    if (f.out == INVALID_HANDLE_VALUE) { CloseHandle(f.in); res = E_OPEN_OUT; goto out; }
    if (!load_ppf(&ppf, &ppf_len)) {
        res = SY_BAD_PATCH;
    } else {
        SyIo io = { rd, wr, prog, &f, &f, NULL };
        res = sy_ptbr_apply(ppf, ppf_len, (unsigned long long)size.QuadPart, &io);
    }
    CloseHandle(f.in);
    if (!CloseHandle(f.out) && res == SY_OK) res = SY_WRITE_ERROR;
    if (res == SY_OK && !MoveFileExW(tmp, g_out_bin, MOVEFILE_REPLACE_EXISTING)) res = SY_WRITE_ERROR;
    if (res != SY_OK) DeleteFileW(tmp);
    if (res == SY_OK) {
        HANDLE h = CreateFileW(cue, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
        const char* text = sy_ptbr_cue_text();
        DWORD put;
        if (h == INVALID_HANDLE_VALUE || !WriteFile(h, text, (DWORD)strlen(text), &put, NULL)) res = SY_WRITE_ERROR;
        if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
    }
out:
    HeapFree(GetProcessHeap(), 0, job);
    PostMessageW(g_wnd, WM_SY_DONE, (WPARAM)res, 0);
    return 0;
}

/* ---- escolha do arquivo -------------------------------------------------- */
static int ends_with(const wchar_t* s, const wchar_t* ext) {
    size_t a = wcslen(s), b = wcslen(ext);
    return a >= b && _wcsicmp(s + a - b, ext) == 0;
}

/* .cue -> caminho do .bin do FILE "...". 0 se não achar. */
static int bin_from_cue(const wchar_t* cue, wchar_t* out, size_t cap) {
    FILE* f = _wfopen(cue, L"rb");
    char line[1024];
    int ok = 0;
    if (!f) return 0;
    while (!ok && fgets(line, sizeof line, f)) {
        char* p = strstr(line, "FILE \"");
        char* q;
        if (!p) continue;
        p += 6;
        q = strchr(p, '"');
        if (!q) continue;
        *q = 0;
        {
            wchar_t name[MAX_PATH], dir[MAX_PATH * 2];
            wchar_t* slash;
            if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, p, -1, name, MAX_PATH))
                MultiByteToWideChar(CP_ACP, 0, p, -1, name, MAX_PATH);
            lstrcpynW(dir, cue, MAX_PATH * 2);
            slash = wcsrchr(dir, L'\\');
            if (slash) *slash = 0;
            swprintf(out, cap, L"%ls\\%ls", dir, name);
            ok = GetFileAttributesW(out) != INVALID_FILE_ATTRIBUTES;
        }
    }
    fclose(f);
    return ok;
}

static int dir_writable(const wchar_t* dir) {
    wchar_t probe[MAX_PATH * 2];
    HANDLE h;
    swprintf(probe, MAX_PATH * 2, L"%ls\\.saiyuki_ptbr_test", dir);
    h = CreateFileW(probe, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_FLAG_DELETE_ON_CLOSE, NULL);
    if (h == INVALID_HANDLE_VALUE) return 0;
    CloseHandle(h);
    return 1;
}

static int ask_folder(wchar_t* out) {
    BROWSEINFOW bi = {0};
    PIDLIST_ABSOLUTE id;
    bi.hwndOwner = g_wnd;
    bi.lpszTitle = T(TX_SAVE_TITLE);
    bi.ulFlags = BIF_RETURNONLYFSDIRS | BIF_NEWDIALOGSTYLE;
    id = SHBrowseForFolderW(&bi);
    if (!id) return 0;
    SHGetPathFromIDListW(id, out);
    CoTaskMemFree(id);
    return 1;
}

static void start(const wchar_t* chosen) {
    Job* job;
    wchar_t* slash;
    if (g_busy) return;
    if (ends_with(chosen, L".zip") || ends_with(chosen, L".7z") || ends_with(chosen, L".rar") ||
        ends_with(chosen, L".chd") || ends_with(chosen, L".pbp") || ends_with(chosen, L".ecm") ||
        ends_with(chosen, L".iso") || ends_with(chosen, L".img")) {
        set_status(T(TX_ERR_FORMAT), C_BAD);
        return;
    }
    job = (Job*)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof *job);
    if (ends_with(chosen, L".cue")) {
        if (!bin_from_cue(chosen, job->in, MAX_PATH * 2)) {
            HeapFree(GetProcessHeap(), 0, job);
            set_status(T(TX_ERR_CUE), C_BAD);
            return;
        }
    } else {
        lstrcpynW(job->in, chosen, MAX_PATH * 2);
    }
    lstrcpynW(job->out_dir, job->in, MAX_PATH * 2);
    slash = wcsrchr(job->out_dir, L'\\');
    if (slash) *slash = 0;
    if (!dir_writable(job->out_dir) && !ask_folder(job->out_dir)) {
        HeapFree(GetProcessHeap(), 0, job);
        return;
    }
    InterlockedExchange(&g_busy, 1);
    ShowWindow(g_open, SW_HIDE);
    EnableWindow(g_pick, FALSE);
    g_progress = 0;
    set_status(T(TX_WORKING), C_TEXT);
    CloseHandle(CreateThread(NULL, 0, worker, job, 0, NULL));
}

static void pick(void) {
    wchar_t path[MAX_PATH * 2] = L"";
    wchar_t filter[256];
    OPENFILENAMEW ofn = {0};
    int n = swprintf(filter, 256, L"%ls", T(TX_FILTER));
    lstrcpyW(filter + n + 1, L"*.bin;*.cue");
    filter[n + 1 + 11 + 1] = 0;
    ofn.lStructSize = sizeof ofn;
    ofn.hwndOwner = g_wnd;
    ofn.lpstrFilter = filter;
    ofn.lpstrFile = path;
    ofn.nMaxFile = MAX_PATH * 2;
    ofn.Flags = OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST | OFN_EXPLORER;
    if (GetOpenFileNameW(&ofn)) start(path);
}

/* ---- desenho ------------------------------------------------------------- */
static void draw_button(const DRAWITEMSTRUCT* d) {
    wchar_t text[128];
    HDC dc = d->hDC;
    RECT r = d->rcItem;
    int down = (d->itemState & ODS_SELECTED) != 0, off = (d->itemState & ODS_DISABLED) != 0;
    HBRUSH bg = CreateSolidBrush(C_NAVY);
    HBRUSH fill = CreateSolidBrush(down ? RGB(90, 71, 24) : C_PANEL);
    HPEN pen = CreatePen(PS_SOLID, S(2), off ? C_DIM : C_GOLD);
    FillRect(dc, &r, bg);
    SelectObject(dc, fill);
    SelectObject(dc, pen);
    RoundRect(dc, r.left + 1, r.top + 1, r.right - 1, r.bottom - 1, S(14), S(14));
    GetWindowTextW(d->hwndItem, text, 128);
    SetBkMode(dc, TRANSPARENT);
    SetTextColor(dc, off ? C_DIM : C_GOLD_HI);
    SelectObject(dc, g_font_button);
    DrawTextW(dc, text, -1, &r, DT_CENTER | DT_VCENTER | DT_SINGLELINE);
    DeleteObject(bg);
    DeleteObject(fill);
    DeleteObject(pen);
}

static void paint(HWND w) {
    PAINTSTRUCT ps;
    RECT cr, r;
    HDC wdc = BeginPaint(w, &ps), dc;
    HBITMAP bmp;
    HBRUSH b;
    GetClientRect(w, &cr);
    dc = CreateCompatibleDC(wdc);
    bmp = CreateCompatibleBitmap(wdc, cr.right, cr.bottom);
    SelectObject(dc, bmp);

    b = CreateSolidBrush(C_NAVY);
    FillRect(dc, &cr, b);
    DeleteObject(b);
    /* faixa dourada no topo */
    r = cr; r.bottom = S(4);
    b = CreateSolidBrush(C_GOLD);
    FillRect(dc, &r, b);
    DeleteObject(b);

    DrawIconEx(dc, S(24), S(24), g_icon_big, S(72), S(72), 0, NULL, DI_NORMAL);
    SetBkMode(dc, TRANSPARENT);
    SelectObject(dc, g_font_title);
    SetTextColor(dc, C_GOLD_HI);
    r.left = S(112); r.top = S(30); r.right = cr.right - S(24); r.bottom = S(66);
    DrawTextW(dc, T(TX_TITLE), -1, &r, DT_LEFT | DT_SINGLELINE);
    SelectObject(dc, g_font_sub);
    SetTextColor(dc, C_GOLD);
    r.top = S(68); r.bottom = S(96);
    DrawTextW(dc, T(TX_SUB), -1, &r, DT_LEFT | DT_SINGLELINE);

    SelectObject(dc, g_font_body);
    SetTextColor(dc, C_TEXT);
    r.left = S(24); r.top = S(120); r.right = cr.right - S(24); r.bottom = S(176);
    DrawTextW(dc, T(TX_HINT), -1, &r, DT_LEFT | DT_WORDBREAK);

    if (g_progress >= 0) {
        RECT bar = { S(24), S(268), cr.right - S(24), S(282) };
        HPEN pen = CreatePen(PS_SOLID, 1, C_GOLD);
        HBRUSH empty = CreateSolidBrush(C_PANEL), full = CreateSolidBrush(C_GOLD);
        SelectObject(dc, pen);
        SelectObject(dc, empty);
        RoundRect(dc, bar.left, bar.top, bar.right, bar.bottom, S(8), S(8));
        bar.right = bar.left + (bar.right - bar.left) * g_progress / 1000;
        if (bar.right > bar.left + S(4)) {
            SelectObject(dc, full);
            RoundRect(dc, bar.left, bar.top, bar.right, bar.bottom, S(8), S(8));
        }
        DeleteObject(pen);
        DeleteObject(empty);
        DeleteObject(full);
    }
    SetTextColor(dc, g_status_color);
    r.left = S(24); r.top = S(296); r.right = cr.right - S(24); r.bottom = S(410);
    DrawTextW(dc, g_status, -1, &r, DT_LEFT | DT_WORDBREAK);

    BitBlt(wdc, 0, 0, cr.right, cr.bottom, dc, 0, 0, SRCCOPY);
    DeleteObject(bmp);
    DeleteDC(dc);
    EndPaint(w, &ps);
}

static HFONT font(int pt, int weight) {
    return CreateFontW(-MulDiv(pt, g_dpi, 72), 0, 0, 0, weight, 0, 0, 0, DEFAULT_CHARSET, 0, 0,
                       CLEARTYPE_QUALITY, 0, L"Segoe UI");
}

static void layout(HWND w) {
    RECT cr;
    GetClientRect(w, &cr);
    MoveWindow(g_pick, S(24), S(192), cr.right - S(48), S(58), TRUE);
    MoveWindow(g_open, S(24), S(416), S(200), S(44), TRUE);
}

static void done(int res) {
    wchar_t msg[2048];
    InterlockedExchange(&g_busy, 0);
    EnableWindow(g_pick, TRUE);
    SetWindowTextW(g_pick, T(TX_PICK_AGAIN));
    g_progress = -1;
    switch (res) {
    case SY_OK:
        swprintf(msg, 2048, T(TX_OK), g_out_bin);
        set_status(msg, C_GOOD);
        g_progress = 1000;
        ShowWindow(g_open, SW_SHOW);
        MessageBeep(MB_OK);
        return;
    case SY_ALREADY_PTBR: set_status(T(TX_ALREADY), C_GOOD); return;
    case SY_WRONG_SIZE: set_status(T(TX_ERR_SIZE), C_BAD); break;
    case SY_WRONG_DISC: set_status(T(TX_ERR_DISC), C_BAD); break;
    case SY_BAD_PATCH: set_status(T(TX_ERR_PATCH), C_BAD); break;
    case SY_READ_ERROR: set_status(T(TX_ERR_READ), C_BAD); break;
    case SY_RESULT_MISMATCH: set_status(T(TX_ERR_RESULT), C_BAD); break;
    case SY_CANCELLED: set_status(T(TX_CANCELLED), C_DIM); break;
    case E_SPACE: set_status(T(TX_ERR_SPACE), C_BAD); break;
    default: set_status(T(TX_ERR_WRITE), C_BAD); break;
    }
    MessageBeep(MB_ICONWARNING);
}

static LRESULT CALLBACK proc(HWND w, UINT m, WPARAM wp, LPARAM lp) {
    switch (m) {
    case WM_CREATE:
        g_wnd = w;
        g_pick = CreateWindowW(L"BUTTON", T(TX_PICK), WS_CHILD | WS_VISIBLE | BS_OWNERDRAW, 0, 0, 0, 0, w,
                               (HMENU)ID_PICK, NULL, NULL);
        g_open = CreateWindowW(L"BUTTON", T(TX_OPEN), WS_CHILD | BS_OWNERDRAW, 0, 0, 0, 0, w,
                               (HMENU)ID_OPEN, NULL, NULL);
        DragAcceptFiles(w, TRUE);
        layout(w);
        return 0;
    case WM_SIZE: layout(w); return 0;
    case WM_ERASEBKGND: return 1;
    case WM_PAINT: paint(w); return 0;
    case WM_DRAWITEM: draw_button((const DRAWITEMSTRUCT*)lp); return TRUE;
    case WM_COMMAND:
        if (LOWORD(wp) == ID_PICK) pick();
        if (LOWORD(wp) == ID_OPEN) {
            wchar_t args[MAX_PATH * 2 + 16];
            swprintf(args, MAX_PATH * 2 + 16, L"/select,\"%ls\"", g_out_bin);
            ShellExecuteW(w, L"open", L"explorer.exe", args, NULL, SW_SHOWNORMAL);
        }
        return 0;
    case WM_DROPFILES: {
        wchar_t path[MAX_PATH * 2];
        if (DragQueryFileW((HDROP)wp, 0, path, MAX_PATH * 2)) start(path);
        DragFinish((HDROP)wp);
        return 0;
    }
    case WM_SY_PROGRESS: {
        RECT bar;
        GetClientRect(w, &bar);
        g_progress = (int)wp;
        bar.top = S(260); bar.bottom = S(290);
        InvalidateRect(w, &bar, FALSE);
        return 0;
    }
    case WM_SY_DONE: done((int)wp); return 0;
    case WM_CLOSE:
        if (g_busy) return 0;   /* não fecha no meio da gravação */
        break;
    case WM_DESTROY: PostQuitMessage(0); return 0;
    }
    return DefWindowProcW(w, m, wp, lp);
}

int WINAPI wWinMain(HINSTANCE inst, HINSTANCE prev, PWSTR cmd, int show) {
    WNDCLASSW wc = {0};
    RECT r;
    HDC screen;
    MSG msg;
    LANGID lang = PRIMARYLANGID(GetUserDefaultUILanguage());
    DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
    (void)prev;
    g_lang = lang == LANG_PORTUGUESE ? L_PT : lang == LANG_SPANISH ? L_ES : L_EN;
    SetProcessDPIAware();
    screen = GetDC(NULL);
    g_dpi = GetDeviceCaps(screen, LOGPIXELSY);
    ReleaseDC(NULL, screen);
    CoInitializeEx(NULL, COINIT_APARTMENTTHREADED);
    g_font_title = font(20, FW_BOLD);
    g_font_sub = font(12, FW_SEMIBOLD);
    g_font_body = font(11, FW_NORMAL);
    g_font_button = font(13, FW_SEMIBOLD);
    g_icon_big = (HICON)LoadImageW(inst, MAKEINTRESOURCEW(IDI_APP), IMAGE_ICON, S(72), S(72), 0);

    wc.lpfnWndProc = proc;
    wc.hInstance = inst;
    wc.hIcon = LoadIconW(inst, MAKEINTRESOURCEW(IDI_APP));
    wc.hCursor = LoadCursorW(NULL, (LPCWSTR)IDC_ARROW);
    wc.lpszClassName = L"SaiyukiTradutor";
    RegisterClassW(&wc);
    r.left = 0; r.top = 0; r.right = S(640); r.bottom = S(480);
    AdjustWindowRect(&r, style, FALSE);
    CreateWindowW(wc.lpszClassName, T(TX_WINDOW), style, CW_USEDEFAULT, CW_USEDEFAULT,
                  r.right - r.left, r.bottom - r.top, NULL, NULL, inst, NULL);
    ShowWindow(g_wnd, show);
    UpdateWindow(g_wnd);
    /* arquivo passado na linha de comando (arrastar até o ícone do .exe) */
    if (cmd && *cmd) {
        wchar_t path[MAX_PATH * 2];
        lstrcpynW(path, cmd[0] == L'"' ? cmd + 1 : cmd, MAX_PATH * 2);
        if (path[0] && path[wcslen(path) - 1] == L'"') path[wcslen(path) - 1] = 0;
        start(path);
    }
    while (GetMessageW(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
    return 0;
}
