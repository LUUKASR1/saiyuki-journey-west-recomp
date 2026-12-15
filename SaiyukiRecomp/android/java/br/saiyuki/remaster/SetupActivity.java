package br.saiyuki.remaster;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.StatFs;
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

import br.saiyuki.tradutor.PtbrPatch;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/**
 * Tela de entrada do Saiyuki Remaster. Com o disco PT-BR já em files/disc/, abre
 * o jogo direto. Sem ele, pede o jogo: o jogador escolhe o .bin original (ou um
 * .zip com ele) e o app aplica a tradução, grava o disco em files/disc/ e abre.
 * O exe recompilado só roda com o disco traduzido.
 */
public class SetupActivity extends Activity {
    private static final int REQ_PICK = 1;
    private static final int NAVY = 0xFF0E1534, PANEL = 0xFF18214A, GOLD = 0xFFC9A24A,
            GOLD_HI = 0xFFF6DC8E, TEXT = 0xFFF4ECD8, BAD = 0xFFF07864;

    private enum S { SUB, HINT, PICK, WORKING, ERR_SIZE, ERR_DISC, ERR_READ, ERR_WRITE,
        ERR_SPACE, ERR_FORMAT, ERR_CUE, ERR_ZIP }

    private static final String[][] STR = {
        { // pt
            "Primeiro passo: escolha o seu jogo",
            "Toque no botão e escolha o arquivo .bin do seu Saiyuki: Journey West (USA), o arquivo grande "
                + "de uns 498 MB. Também serve um .zip com o .bin dentro. O app aplica a tradução, guarda "
                + "uma cópia própria e abre o jogo. Isso só é feito uma vez; depois, o arquivo original "
                + "pode ser apagado se quiser.",
            "Escolher o jogo", "Preparando o jogo… não feche o app.",
            "Este arquivo não é o Saiyuki: Journey West (USA). Escolha o .bin do jogo (cerca de 498 MB).",
            "Este .bin não é a versão esperada (USA, SLUS-01381) ou está danificado.",
            "Não foi possível ler o arquivo escolhido.",
            "Não foi possível gravar o jogo no aparelho.",
            "Falta espaço: libere cerca de 500 MB no aparelho e tente de novo.",
            "Esse formato não é aceito. Use o .bin (ou um .zip com o .bin dentro). "
                + "Se o jogo veio em .7z ou .rar, extraia primeiro.",
            "Você escolheu o .cue. Escolha o .bin, que é o arquivo grande ao lado dele.",
            "Não achei o .bin do jogo dentro deste .zip.",
        },
        { // en
            "First step: choose your game",
            "Tap the button and pick the .bin file of your Saiyuki: Journey West (USA), the big file of "
                + "about 498 MB. A .zip with the .bin inside also works. The app applies the translation, "
                + "keeps its own copy and opens the game. This is done only once; afterwards the original "
                + "file can be deleted if you want.",
            "Choose the game", "Preparing the game… don't close the app.",
            "This file is not Saiyuki: Journey West (USA). Pick the game's .bin (about 498 MB).",
            "This .bin is not the expected version (USA, SLUS-01381), or it is damaged.",
            "Could not read the chosen file.",
            "Could not save the game on the device.",
            "Not enough space: free about 500 MB on the device and try again.",
            "This format is not supported. Use the .bin (or a .zip with the .bin inside). "
                + "If the game came as .7z or .rar, extract it first.",
            "You picked the .cue. Pick the .bin, the big file next to it.",
            "The game's .bin was not found inside this .zip.",
        },
        { // es
            "Primer paso: elige tu juego",
            "Toca el botón y elige el archivo .bin de tu Saiyuki: Journey West (USA), el archivo grande de "
                + "unos 498 MB. También sirve un .zip con el .bin dentro. La app aplica la traducción, "
                + "guarda su propia copia y abre el juego. Solo se hace una vez; después puedes borrar el "
                + "archivo original si quieres.",
            "Elegir el juego", "Preparando el juego… no cierres la app.",
            "Este archivo no es Saiyuki: Journey West (USA). Elige el .bin del juego (unos 498 MB).",
            "Este .bin no es la versión esperada (USA, SLUS-01381) o está dañado.",
            "No se pudo leer el archivo elegido.",
            "No se pudo guardar el juego en el dispositivo.",
            "Falta espacio: libera unos 500 MB en el dispositivo y vuelve a intentarlo.",
            "Ese formato no es compatible. Usa el .bin (o un .zip con el .bin dentro). "
                + "Si el juego vino en .7z o .rar, extráelo primero.",
            "Elegiste el .cue. Elige el .bin, el archivo grande que está a su lado.",
            "No se encontró el .bin del juego dentro de este .zip.",
        },
    };

    private int lang;
    private Button pick;
    private ProgressBar bar;
    private TextView status;
    private volatile boolean busy;

    private String t(S s) { return STR[lang][s.ordinal()]; }

    private int dp(float v) {
        return (int) TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics());
    }

    private File discDir() {
        File d = new File(getExternalFilesDir(null), "disc");
        if (!d.isDirectory()) d.mkdirs();
        return d;
    }

    /** Há um .cue em disc/ com o .bin traduzido (ou qualquer .cue que o jogador tenha posto lá). */
    private boolean hasDisc() {
        File bin = new File(discDir(), PtbrPatch.BIN);
        if (bin.length() == PtbrPatch.DISC_SIZE && new File(discDir(), PtbrPatch.CUE).isFile()) return true;
        File[] files = discDir().listFiles();
        if (files != null)
            for (File f : files)
                if (f.getName().toLowerCase(Locale.ROOT).endsWith(".cue") && !f.getName().equals(PtbrPatch.CUE))
                    return true;   // o runtime traduz um .cue original posto à mão (src/saiyuki_disc.c)
        return false;
    }

    private void play() {
        startActivity(new Intent(this, SaiyukiActivity.class));
        finish();
    }

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        if (hasDisc()) { play(); return; }
        String l = Locale.getDefault().getLanguage();
        lang = l.equals("pt") ? 0 : l.equals("es") ? 2 : 1;
        getWindow().setStatusBarColor(NAVY);
        getWindow().setNavigationBarColor(NAVY);

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        col.setPadding(dp(32), dp(24), dp(32), dp(96));
        col.setBackgroundColor(NAVY);

        LinearLayout head = new LinearLayout(this);
        head.setGravity(Gravity.CENTER_VERTICAL);
        ImageView icon = new ImageView(this);
        icon.setImageResource(getResources().getIdentifier("ic_launcher", "mipmap", getPackageName()));
        head.addView(icon, new LinearLayout.LayoutParams(dp(72), dp(72)));
        LinearLayout names = new LinearLayout(this);
        names.setOrientation(LinearLayout.VERTICAL);
        names.setPadding(dp(16), 0, 0, 0);
        names.addView(text("Saiyuki Remaster", 24, GOLD_HI, true));
        names.addView(text(t(S.SUB), 15, GOLD, true));
        head.addView(names);
        col.addView(head);

        TextView hint = text(t(S.HINT), 16, TEXT, false);
        hint.setPadding(0, dp(20), 0, dp(20));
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
        bp.topMargin = dp(20);
        col.addView(bar, bp);

        status = text("", 16, TEXT, false);
        status.setPadding(0, dp(12), 0, 0);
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
        if (req != REQ_PICK || res != RESULT_OK || data == null || data.getData() == null) return;
        Uri uri = data.getData();
        String name = "";
        long size = -1;
        try (android.database.Cursor c = getContentResolver().query(uri, null, null, null, null)) {
            if (c != null && c.moveToFirst()) {
                int n = c.getColumnIndex(android.provider.OpenableColumns.DISPLAY_NAME);
                int s = c.getColumnIndex(android.provider.OpenableColumns.SIZE);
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
        if (!low.endsWith(".zip") && size >= 0 && size != PtbrPatch.DISC_SIZE) { setStatus(t(S.ERR_SIZE), BAD); return; }
        start(uri);
    }

    private void start(Uri input) {
        busy = true;
        pick.setEnabled(false);
        bar.setProgress(0);
        bar.setVisibility(View.VISIBLE);
        setStatus(t(S.WORKING), TEXT);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        new Thread(() -> {
            String err;
            try {
                err = work(input);
            } catch (Throwable e) {
                err = t(S.ERR_WRITE);
            }
            final String msg = err;
            runOnUiThread(() -> {
                busy = false;
                getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                if (msg == null) { play(); return; }
                pick.setEnabled(true);
                bar.setVisibility(View.INVISIBLE);
                setStatus(msg, BAD);
            });
        }, "preparar-disco").start();
    }

    /** null = pronto; senão a mensagem de erro. */
    private String work(Uri input) {
        byte[] ppf;
        try (InputStream a = getAssets().open("data/assets/ptbr.ppf")) {
            ByteArrayOutputStream b = new ByteArrayOutputStream(3 << 20);
            byte[] buf = new byte[1 << 16];
            for (int n; (n = a.read(buf)) > 0; ) b.write(buf, 0, n);
            ppf = b.toByteArray();
        } catch (IOException e) {
            return t(S.ERR_WRITE);
        }
        File dir = discDir();
        try {
            if (new StatFs(dir.getPath()).getAvailableBytes() < PtbrPatch.DISC_SIZE + (16L << 20)) return t(S.ERR_SPACE);
        } catch (Exception ignored) {
        }
        File bin = new File(dir, PtbrPatch.BIN), tmp = new File(dir, PtbrPatch.BIN + ".tmp");
        PtbrPatch.Result r;
        long[] size = new long[1];
        try (InputStream in = PtbrPatch.openGame(getContentResolver(), input, size)) {
            if (in == null) return t(S.ERR_ZIP);
            try (OutputStream os = new FileOutputStream(tmp)) {
                r = new PtbrPatch(ppf).apply(in, size[0], os, pm -> {
                    runOnUiThread(() -> bar.setProgress(pm));
                    return false;
                });
            }
        } catch (IOException e) {
            tmp.delete();
            String m = String.valueOf(e.getMessage());
            return m.contains("ENOSPC") || m.contains("No space") ? t(S.ERR_SPACE) : t(S.ERR_READ);
        }
        /* Já traduzido: a saída é idêntica à entrada, então serve do mesmo jeito. */
        if (r != PtbrPatch.Result.OK && r != PtbrPatch.Result.ALREADY_PTBR) {
            tmp.delete();
            switch (r) {
                case WRONG_SIZE: return t(S.ERR_SIZE);
                case WRONG_DISC: return t(S.ERR_DISC);
                default: return t(S.ERR_WRITE);
            }
        }
        bin.delete();
        if (!tmp.renameTo(bin)) { tmp.delete(); return t(S.ERR_WRITE); }
        try (OutputStream os = new FileOutputStream(new File(dir, PtbrPatch.CUE))) {
            os.write(PtbrPatch.cueText(PtbrPatch.BIN).getBytes(StandardCharsets.UTF_8));
        } catch (IOException e) {
            return t(S.ERR_WRITE);
        }
        return null;
    }
}
