package br.saiyuki.tradutor;

import android.app.Activity;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.StatFs;
import android.provider.DocumentsContract;
import android.provider.MediaStore;
import android.provider.OpenableColumns;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/** Tradutor PT-BR para Android: escolhe o .bin (ou .zip) do jogo, aplica o patch
 *  e salva o disco traduzido em Downloads/Saiyuki PT-BR. Não contém nada do jogo. */
public class TradutorActivity extends Activity {
    private static final int REQ_PICK = 1, REQ_TREE = 2;
    private static final String FOLDER = "Saiyuki PT-BR";

    private static final int NAVY = 0xFF0E1534, PANEL = 0xFF18214A, GOLD = 0xFFC9A24A,
            GOLD_HI = 0xFFF6DC8E, TEXT = 0xFFF4ECD8, BAD = 0xFFF07864, GOOD = 0xFF96DC8C;

    private enum S { TITLE, SUB, HINT, PICK, PICK_AGAIN, WORKING, OK, ALREADY, ERR_SIZE, ERR_DISC,
        ERR_PATCH, ERR_READ, ERR_WRITE, ERR_RESULT, ERR_SPACE, ERR_FORMAT, ERR_CUE, ERR_ZIP, FOLDER_ASK }

    private static final String[][] STR = {
        { // pt
            "Saiyuki: Journey West", "Tradução para português do Brasil",
            "Toque no botão e escolha o arquivo .bin do seu jogo (o arquivo grande, de uns 498 MB). "
                + "Também serve o .zip que tem o .bin dentro. O original não é alterado.",
            "Escolher o jogo", "Traduzir outro arquivo", "Traduzindo… não feche o app.",
            "Pronto! O jogo traduzido foi salvo em:\n%s\n\nNo seu emulador de PS1 (DuckStation, ePSXe…), "
                + "abra o arquivo \"Saiyuki - Journey West (PT-BR).cue\" dessa pasta.",
            "Este disco já está traduzido. É só jogar!",
            "Este arquivo não é o Saiyuki: Journey West (USA). Escolha o .bin do jogo (cerca de 498 MB).",
            "Este .bin não é a versão esperada (USA, SLUS-01381) ou está danificado.",
            "O patch do app está danificado. Instale o tradutor de novo.",
            "Não foi possível ler o arquivo escolhido.",
            "Não foi possível salvar o jogo traduzido.",
            "O resultado não conferiu. Tente de novo; se repetir, o seu .bin pode estar danificado.",
            "Falta espaço: libere cerca de 500 MB no aparelho e tente de novo.",
            "Esse formato não é aceito. Use o .bin (ou um .zip com o .bin dentro). "
                + "Se o jogo veio em .7z ou .rar, extraia primeiro.",
            "Você escolheu o .cue. Escolha o .bin, que é o arquivo grande ao lado dele.",
            "Não achei o .bin do jogo dentro deste .zip.",
            "Escolha a pasta onde o jogo traduzido será salvo.",
        },
        { // en
            "Saiyuki: Journey West", "Brazilian Portuguese translation",
            "Tap the button and pick your game's .bin file (the big one, about 498 MB). "
                + "A .zip with the .bin inside also works. The original is not changed.",
            "Choose the game", "Translate another file", "Translating… don't close the app.",
            "Done! The translated game was saved to:\n%s\n\nIn your PS1 emulator (DuckStation, ePSXe…), "
                + "open \"Saiyuki - Journey West (PT-BR).cue\" from that folder.",
            "This disc is already translated. Just play!",
            "This file is not Saiyuki: Journey West (USA). Pick the game's .bin (about 498 MB).",
            "This .bin is not the expected version (USA, SLUS-01381), or it is damaged.",
            "The app's patch is damaged. Reinstall the translator.",
            "Could not read the chosen file.",
            "Could not save the translated game.",
            "The result did not match. Try again; if it repeats, your .bin may be damaged.",
            "Not enough space: free about 500 MB on the device and try again.",
            "This format is not supported. Use the .bin (or a .zip with the .bin inside). "
                + "If the game came as .7z or .rar, extract it first.",
            "You picked the .cue. Pick the .bin, the big file next to it.",
            "The game's .bin was not found inside this .zip.",
            "Choose the folder where the translated game will be saved.",
        },
        { // es
            "Saiyuki: Journey West", "Traducción al portugués de Brasil",
            "Toca el botón y elige el archivo .bin de tu juego (el grande, de unos 498 MB). "
                + "También sirve un .zip con el .bin dentro. El original no se modifica.",
            "Elegir el juego", "Traducir otro archivo", "Traduciendo… no cierres la app.",
            "¡Listo! El juego traducido se guardó en:\n%s\n\nEn tu emulador de PS1 (DuckStation, ePSXe…), "
                + "abre \"Saiyuki - Journey West (PT-BR).cue\" de esa carpeta.",
            "Este disco ya está traducido. ¡Solo juega!",
            "Este archivo no es Saiyuki: Journey West (USA). Elige el .bin del juego (unos 498 MB).",
            "Este .bin no es la versión esperada (USA, SLUS-01381) o está dañado.",
            "El parche de la app está dañado. Instala el traductor de nuevo.",
            "No se pudo leer el archivo elegido.",
            "No se pudo guardar el juego traducido.",
            "El resultado no coincide. Inténtalo de nuevo; si se repite, tu .bin puede estar dañado.",
            "Falta espacio: libera unos 500 MB en el dispositivo y vuelve a intentarlo.",
            "Ese formato no es compatible. Usa el .bin (o un .zip con el .bin dentro). "
                + "Si el juego vino en .7z o .rar, extráelo primero.",
            "Elegiste el .cue. Elige el .bin, el archivo grande que está a su lado.",
            "No se encontró el .bin del juego dentro de este .zip.",
            "Elige la carpeta donde se guardará el juego traducido.",
        },
    };

    private int lang;
    private Button pick;
    private ProgressBar bar;
    private TextView status;
    private volatile boolean busy;
    private Uri pendingInput;

    private String t(S s) { return STR[lang][s.ordinal()]; }

    private int dp(float v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics());
    }

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        String l = Locale.getDefault().getLanguage();
        lang = l.equals("pt") ? 0 : l.equals("es") ? 2 : 1;
        getWindow().setStatusBarColor(NAVY);
        getWindow().setNavigationBarColor(NAVY);

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setPadding(dp(24), dp(28), dp(24), dp(96));
        col.setBackgroundColor(NAVY);

        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        ImageView icon = new ImageView(this);
        icon.setImageResource(getResources().getIdentifier("ic_launcher", "mipmap", getPackageName()));
        head.addView(icon, new LinearLayout.LayoutParams(dp(72), dp(72)));
        LinearLayout names = new LinearLayout(this);
        names.setOrientation(LinearLayout.VERTICAL);
        names.setPadding(dp(16), 0, 0, 0);
        names.addView(text(t(S.TITLE), 24, GOLD_HI, true));
        names.addView(text(t(S.SUB), 15, GOLD, true));
        head.addView(names);
        col.addView(head);

        TextView hint = text(t(S.HINT), 16, TEXT, false);
        hint.setPadding(0, dp(24), 0, dp(24));
        col.addView(hint);

        pick = new Button(this);
        pick.setText(t(S.PICK));
        pick.setAllCaps(false);
        pick.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
        pick.setTextColor(GOLD_HI);
        pick.setTypeface(Typeface.DEFAULT_BOLD);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(PANEL);
        bg.setCornerRadius(dp(14));
        bg.setStroke(dp(2), GOLD);
        pick.setBackground(bg);
        pick.setOnClickListener(v -> choose());
        col.addView(pick, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, dp(64)));

        bar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(1000);
        bar.setProgressTintList(android.content.res.ColorStateList.valueOf(GOLD));
        bar.setProgressBackgroundTintList(android.content.res.ColorStateList.valueOf(PANEL));
        bar.setVisibility(View.INVISIBLE);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, dp(16));
        bp.topMargin = dp(24);
        col.addView(bar, bp);

        status = text("", 16, TEXT, false);
        status.setPadding(0, dp(16), 0, 0);
        status.setTextIsSelectable(true);
        col.addView(status);

        ScrollView sv = new ScrollView(this);
        sv.setFillViewport(true);
        sv.setBackgroundColor(NAVY);
        sv.setFitsSystemWindows(true);
        sv.addView(col);
        setContentView(sv);
    }

    private TextView text(String s, float sp, int color, boolean bold) {
        TextView v = new TextView(this);
        v.setText(s);
        v.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        v.setTextColor(color);
        if (bold) v.setTypeface(Typeface.DEFAULT_BOLD);
        return v;
    }

    private void setStatus(String s, int color) {
        status.setText(s);
        status.setTextColor(color);
    }

    @Override
    public void onBackPressed() {
        if (!busy) super.onBackPressed();
    }

    private void choose() {
        if (busy) return;
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        startActivityForResult(i, REQ_PICK);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (res != RESULT_OK || data == null || data.getData() == null) return;
        if (req == REQ_PICK) {
            picked(data.getData());
        } else if (req == REQ_TREE && pendingInput != null) {
            Uri tree = data.getData();
            try {
                getContentResolver().takePersistableUriPermission(tree,
                        Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION);
            } catch (SecurityException ignored) {
            }
            prefs().edit().putString("tree", tree.toString()).apply();
            start(pendingInput, tree);
        }
    }

    private SharedPreferences prefs() { return getSharedPreferences("tradutor", MODE_PRIVATE); }

    private void picked(Uri uri) {
        String name = "";
        long size = -1;
        try (Cursor c = getContentResolver().query(uri, null, null, null, null)) {
            if (c != null && c.moveToFirst()) {
                int n = c.getColumnIndex(OpenableColumns.DISPLAY_NAME), s = c.getColumnIndex(OpenableColumns.SIZE);
                if (n >= 0 && !c.isNull(n)) name = c.getString(n);
                if (s >= 0 && !c.isNull(s)) size = c.getLong(s);
            }
        } catch (Exception ignored) {
        }
        String low = name.toLowerCase(Locale.ROOT);
        if (low.endsWith(".cue")) { setStatus(t(S.ERR_CUE), BAD); return; }
        if (low.endsWith(".7z") || low.endsWith(".rar") || low.endsWith(".chd") || low.endsWith(".pbp")
                || low.endsWith(".ecm") || low.endsWith(".iso") || low.endsWith(".img")) {
            setStatus(t(S.ERR_FORMAT), BAD);
            return;
        }
        if (!low.endsWith(".zip") && size >= 0 && size != PtbrPatch.DISC_SIZE) {
            setStatus(t(S.ERR_SIZE), BAD);
            return;
        }
        if (Build.VERSION.SDK_INT >= 29) {
            start(uri, null);
            return;
        }
        String saved = prefs().getString("tree", null);
        if (saved != null) {
            for (android.content.UriPermission p : getContentResolver().getPersistedUriPermissions())
                if (p.getUri().toString().equals(saved) && p.isWritePermission()) { start(uri, p.getUri()); return; }
        }
        pendingInput = uri;
        setStatus(t(S.FOLDER_ASK), TEXT);
        startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE), REQ_TREE);
    }

    private void start(Uri input, Uri tree) {
        busy = true;
        pick.setEnabled(false);
        bar.setProgress(0);
        bar.setVisibility(View.VISIBLE);
        setStatus(t(S.WORKING), TEXT);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        new Thread(() -> {
            final String[] msg = new String[1];
            final int[] color = { BAD };
            try {
                work(input, tree, msg, color);
            } catch (Throwable e) {
                msg[0] = t(S.ERR_WRITE);
            }
            runOnUiThread(() -> {
                busy = false;
                pick.setEnabled(true);
                pick.setText(t(S.PICK_AGAIN));
                if (color[0] != GOOD) bar.setVisibility(View.INVISIBLE);
                getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                setStatus(msg[0], color[0]);
            });
        }, "tradutor").start();
    }

    /** Saída: arquivo .bin criado no destino, com o nome que o sistema realmente usou. */
    private static final class Out { Uri uri; String name; }

    private void work(Uri input, Uri tree, String[] msg, int[] color) {
        byte[] ppf;
        try (InputStream a = getAssets().open("ptbr.ppf")) {
            ppf = readAll(a);
        } catch (IOException e) {
            msg[0] = t(S.ERR_PATCH);
            return;
        }
        if (freeSpace() < PtbrPatch.DISC_SIZE + (16L << 20)) { msg[0] = t(S.ERR_SPACE); return; }

        ContentResolver cr = getContentResolver();
        Out out = null;
        PtbrPatch.Result r;
        long[] size = new long[1];
        try (InputStream in = PtbrPatch.openGame(cr, input, size)) {
            if (in == null) { msg[0] = t(S.ERR_ZIP); return; }
            long sizeHint = size[0];
            out = create(tree, PtbrPatch.BIN);
            if (out == null) { msg[0] = t(S.ERR_WRITE); return; }
            try (OutputStream os = cr.openOutputStream(out.uri, "w")) {
                if (os == null) throw new IOException("saida");
                r = new PtbrPatch(ppf).apply(in, sizeHint, os, pm -> {
                    runOnUiThread(() -> bar.setProgress(pm));
                    return false;
                });
            }
        } catch (IOException e) {
            discard(out);
            String m = String.valueOf(e.getMessage());
            msg[0] = m.contains("ENOSPC") || m.contains("No space") ? t(S.ERR_SPACE)
                    : out == null ? t(S.ERR_READ) : t(S.ERR_WRITE);
            return;
        }
        if (r != PtbrPatch.Result.OK) {
            discard(out);
            switch (r) {
                case ALREADY_PTBR: msg[0] = t(S.ALREADY); color[0] = GOOD; break;
                case WRONG_SIZE: msg[0] = t(S.ERR_SIZE); break;
                case WRONG_DISC: msg[0] = t(S.ERR_DISC); break;
                case BAD_PATCH: msg[0] = t(S.ERR_PATCH); break;
                default: msg[0] = t(S.ERR_RESULT); break;
            }
            return;
        }
        // .cue apontando para o nome real do .bin (o sistema pode ter acrescentado " (1)")
        Out cue = create(tree, PtbrPatch.CUE);
        try {
            if (cue == null) throw new IOException("cue");
            try (OutputStream os = cr.openOutputStream(cue.uri, "w")) {
                if (os == null) throw new IOException("cue");
                os.write(PtbrPatch.cueText(out.name).getBytes(StandardCharsets.UTF_8));
            }
        } catch (IOException e) {
            discard(out);
            discard(cue);
            msg[0] = t(S.ERR_WRITE);
            return;
        }
        publish(out);
        publish(cue);
        String where = tree == null ? Environment.DIRECTORY_DOWNLOADS + " › " + FOLDER : folderName(tree);
        msg[0] = String.format(t(S.OK), where);
        color[0] = GOOD;
    }

    private long freeSpace() {
        try {
            return new StatFs(Environment.getExternalStorageDirectory().getPath()).getAvailableBytes();
        } catch (Exception e) {
            return Long.MAX_VALUE;   // sem como medir: deixa a gravação decidir
        }
    }

    private Out create(Uri tree, String name) {
        ContentResolver cr = getContentResolver();
        Out o = new Out();
        try {
            if (tree == null) {
                String rel = Environment.DIRECTORY_DOWNLOADS + "/" + FOLDER + "/";
                removeOwn(rel, name);
                ContentValues v = new ContentValues();
                v.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                v.put(MediaStore.MediaColumns.MIME_TYPE, "application/octet-stream");
                v.put(MediaStore.MediaColumns.RELATIVE_PATH, rel);
                v.put(MediaStore.MediaColumns.IS_PENDING, 1);
                o.uri = cr.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
            } else {
                Uri dir = DocumentsContract.buildDocumentUriUsingTree(tree, DocumentsContract.getTreeDocumentId(tree));
                o.uri = DocumentsContract.createDocument(cr, dir, "application/octet-stream", name);
            }
        } catch (Exception e) {
            return null;
        }
        if (o.uri == null) return null;
        o.name = name;
        try (Cursor c = cr.query(o.uri, new String[] { OpenableColumns.DISPLAY_NAME }, null, null, null)) {
            if (c != null && c.moveToFirst() && !c.isNull(0)) o.name = c.getString(0);
        } catch (Exception ignored) {
        }
        return o;
    }

    /** Apaga a cópia anterior que este app salvou com o mesmo nome (arquivos de outros apps ficam). */
    private void removeOwn(String rel, String name) {
        try {
            getContentResolver().delete(MediaStore.Downloads.EXTERNAL_CONTENT_URI,
                    MediaStore.MediaColumns.RELATIVE_PATH + "=? AND " + MediaStore.MediaColumns.DISPLAY_NAME + "=?",
                    new String[] { rel, name });
        } catch (Exception ignored) {
        }
    }

    private void publish(Out o) {
        if (o == null || Build.VERSION.SDK_INT < 29 || !"media".equals(o.uri.getAuthority())) return;
        ContentValues v = new ContentValues();
        v.put(MediaStore.MediaColumns.IS_PENDING, 0);
        getContentResolver().update(o.uri, v, null, null);
    }

    private void discard(Out o) {
        if (o == null) return;
        try {
            if ("media".equals(o.uri.getAuthority())) getContentResolver().delete(o.uri, null, null);
            else DocumentsContract.deleteDocument(getContentResolver(), o.uri);
        } catch (Exception ignored) {
        }
    }

    private String folderName(Uri tree) {
        String id = DocumentsContract.getTreeDocumentId(tree);
        int colon = id.indexOf(':');
        return colon >= 0 ? id.substring(colon + 1) : id;
    }

    private static byte[] readAll(InputStream in) throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream(3 << 20);
        byte[] buf = new byte[1 << 16];
        int n;
        while ((n = in.read(buf)) > 0) b.write(buf, 0, n);
        return b.toByteArray();
    }
}
