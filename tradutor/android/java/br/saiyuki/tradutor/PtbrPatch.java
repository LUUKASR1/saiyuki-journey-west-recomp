package br.saiyuki.tradutor;

import android.content.ContentResolver;
import android.net.Uri;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Locale;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;

/** Aplica o PPF 3.0 da tradução num disco original, numa passada só.
 *  Mesma lógica de tradutor/core/sy_ptbr.c: confere o SHA-1 da entrada e da saída.
 *  Usado pelo tradutor e pela tela inicial do Saiyuki Remaster. */
public final class PtbrPatch {
    public static final long DISC_SIZE = 522226320L;
    public static final String SHA1_USA = "c945fb365b6e1407ce681d2fae64c6a29f4cb61c";
    public static final String SHA1_PTBR = "dbd137e0c9c7c143c08abc1e68bc9b3ed9194647";
    public static final String BIN = "Saiyuki - Journey West (PT-BR).bin";
    public static final String CUE = "Saiyuki - Journey West (PT-BR).cue";

    public enum Result { OK, ALREADY_PTBR, WRONG_SIZE, WRONG_DISC, BAD_PATCH, RESULT_MISMATCH, CANCELLED }

    public interface Progress { boolean update(int permille); }   // true = cancelar

    public static String cueText(String binName) {
        return "FILE \"" + binName + "\" BINARY\r\n  TRACK 01 MODE2/2352\r\n    INDEX 01 00:00:00\r\n";
    }

    private final byte[] ppf;
    private long[] off;
    private int[] pos, len;
    private int count;

    public PtbrPatch(byte[] ppf) { this.ppf = ppf; }

    private boolean parse() {
        if (ppf.length < 60 || ppf[0] != 'P' || ppf[1] != 'P' || ppf[2] != 'F' || ppf[3] != '3'
                || ppf[4] != '0' || ppf[5] != 2) return false;
        boolean undo = ppf[58] != 0;
        int p = 60 + (ppf[57] != 0 ? 1024 : 0);
        int cap = 4096;
        off = new long[cap]; pos = new int[cap]; len = new int[cap];
        while (p < ppf.length) {
            if (p + 9 > ppf.length) return false;
            long o = 0;
            for (int i = 7; i >= 0; --i) o = (o << 8) | (ppf[p + i] & 0xFF);
            int n = ppf[p + 8] & 0xFF;
            p += 9;
            if (p + n * (undo ? 2 : 1) > ppf.length || o < 0 || o + n > DISC_SIZE) return false;
            if (count == cap) {
                cap *= 2;
                off = Arrays.copyOf(off, cap); pos = Arrays.copyOf(pos, cap); len = Arrays.copyOf(len, cap);
            }
            off[count] = o; pos[count] = p; len[count] = n;
            ++count;
            p += n * (undo ? 2 : 1);
        }
        // O PPF da tradução já vem em ordem crescente; confere para não depender disso.
        for (int i = 1; i < count; ++i) if (off[i] < off[i - 1]) return false;
        return true;
    }

    /** sizeHint < 0 = desconhecido (ex.: dentro de um .zip); aí só o SHA-1 decide. */
    public Result apply(InputStream in, long sizeHint, OutputStream out, Progress progress) throws IOException {
        if (sizeHint >= 0 && sizeHint != DISC_SIZE) return Result.WRONG_SIZE;
        if (!parse()) return Result.BAD_PATCH;
        MessageDigest din, dout;
        try {
            din = MessageDigest.getInstance("SHA-1");
            dout = MessageDigest.getInstance("SHA-1");
        } catch (Exception e) {
            throw new IOException(e);
        }
        byte[] buf = new byte[1 << 20];
        long at = 0;
        int first = 0, lastPm = -1;
        while (at < DISC_SIZE) {
            int want = (int) Math.min(buf.length, DISC_SIZE - at), got = 0;
            while (got < want) {
                int r = in.read(buf, got, want - got);
                if (r < 0) return Result.WRONG_SIZE;
                got += r;
            }
            din.update(buf, 0, want);
            long end = at + want;
            while (first < count && off[first] + len[first] <= at) ++first;
            for (int i = first; i < count && off[i] < end; ++i) {
                long a = Math.max(off[i], at), b = Math.min(off[i] + len[i], end);
                if (b > a) System.arraycopy(ppf, pos[i] + (int) (a - off[i]), buf, (int) (a - at), (int) (b - a));
            }
            dout.update(buf, 0, want);
            out.write(buf, 0, want);
            at = end;
            int pm = (int) (at * 1000 / DISC_SIZE);
            if (pm != lastPm) {
                lastPm = pm;
                if (progress != null && progress.update(pm)) return Result.CANCELLED;
            }
        }
        if (in.read() >= 0) return Result.WRONG_SIZE;   // arquivo maior que o disco
        String hin = hex(din.digest()), hout = hex(dout.digest());
        if (hin.equals(SHA1_PTBR)) return Result.ALREADY_PTBR;
        if (!hin.equals(SHA1_USA)) return Result.WRONG_DISC;
        if (!hout.equals(SHA1_PTBR)) return Result.RESULT_MISMATCH;
        return Result.OK;
    }

    /** Abre o jogo escolhido. Num .zip, posiciona na entrada .bin do disco.
     *  size[0] recebe o tamanho conhecido (-1 dentro de .zip). null = .zip sem o .bin. */
    public static InputStream openGame(ContentResolver cr, Uri uri, long[] size) throws IOException {
        boolean zip;
        try (InputStream h = cr.openInputStream(uri)) {
            byte[] m = new byte[4];
            zip = h != null && h.read(m) == 4 && m[0] == 'P' && m[1] == 'K' && m[2] == 3 && m[3] == 4;
        }
        InputStream raw = cr.openInputStream(uri);
        if (raw == null) throw new IOException("leitura");
        size[0] = DISC_SIZE;
        if (!zip) return raw;
        ZipInputStream z = new ZipInputStream(raw);
        for (ZipEntry e; (e = z.getNextEntry()) != null; ) {
            if (!e.isDirectory() && e.getName().toLowerCase(Locale.ROOT).endsWith(".bin")
                    && (e.getSize() < 0 || e.getSize() == DISC_SIZE)) {
                size[0] = -1;
                return z;
            }
        }
        z.close();
        return null;
    }

    private static String hex(byte[] d) {
        StringBuilder s = new StringBuilder(40);
        for (byte b : d) s.append(String.format("%02x", b & 0xFF));
        return s.toString();
    }
}
