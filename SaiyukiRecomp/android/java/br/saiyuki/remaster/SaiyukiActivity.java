package br.saiyuki.remaster;

import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.res.AssetManager;
import android.os.Bundle;
import android.system.Os;
import android.util.Log;

import org.libsdl.app.SDLActivity;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;

/**
 * Saiyuki Remaster: SDL3 activity for the recompiled game (libmain.so).
 *
 * The game data shipped in the APK (assets/data: game.toml, mods/, assets/,
 * bios/) is copied to the app's external files directory on the first start
 * after each install or update; the native side works from that directory.
 * The player's disc image goes in its disc/ folder (see android/README.md).
 */
public class SaiyukiActivity extends SDLActivity {
    private static final String TAG = "Saiyuki";

    @Override
    protected String[] getLibraries() {
        return new String[] { "SDL3", "main" };
    }

    @Override
    protected String getMainFunction() {
        return "main";
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        installData();
        importFiles();
        /* Optional developer files in the data directory: env.txt holds
         * KEY=VALUE lines for the runtime, args.txt extra arguments. */
        for (String line : readLines(new File(getExternalFilesDir(null), "env.txt"))) {
            int eq = line.indexOf('=');
            if (eq <= 0) continue;
            try {
                Os.setenv(line.substring(0, eq).trim(), line.substring(eq + 1).trim(), true);
            } catch (Exception e) {
                Log.w(TAG, "setenv " + line, e);
            }
        }
        super.onCreate(savedInstanceState);
        /* On-screen controller (hidden while a gamepad is connected). */
        try {
            touch = new TouchOverlay(this, getExternalFilesDir(null));
            addContentView(touch, new android.view.ViewGroup.LayoutParams(
                    android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                    android.view.ViewGroup.LayoutParams.MATCH_PARENT));
        } catch (Throwable t) {
            Log.w(TAG, "touch controls", t);
        }
    }

    private TouchOverlay touch;

    @Override
    protected void onResume() {
        super.onResume();
        if (touch != null) touch.resend();
    }

    private static ArrayList<String> readLines(File f) {
        ArrayList<String> out = new ArrayList<>();
        if (!f.isFile()) return out;
        try (BufferedReader r = new BufferedReader(new FileReader(f))) {
            for (String l; (l = r.readLine()) != null; ) {
                l = l.trim();
                if (!l.isEmpty() && !l.startsWith("#")) out.add(l);
            }
        } catch (IOException e) {
            Log.w(TAG, "reading " + f, e);
        }
        return out;
    }

    /* Called by the native side (psx_relaunch_self_with) for the in-game menu's
     * restart after a mod or setting change: RelaunchActivity, in its own
     * process, ends this process and opens the game again. */
    public void relaunch() {
        Intent i = new Intent(this, RelaunchActivity.class);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        i.putExtra(RelaunchActivity.EXTRA_PID, android.os.Process.myPid());
        startActivity(i);
    }

    @Override
    protected String[] getArguments() {
        ArrayList<String> args = new ArrayList<>();
        args.add("--no-launcher");
        args.add("--renderer");
        args.add("opengl");   /* OpenGL ES 3.2: HD HUD/text, lighting (args.txt can pick vulkan) */
        File cue = findDisc();
        if (cue != null) {
            args.add("--disc");
            args.add(cue.getAbsolutePath());
        } else {
            Log.w(TAG, "no .cue in " + discDir() + ": copy the disc image there");
        }
        args.addAll(readLines(new File(getExternalFilesDir(null), "args.txt")));
        return args.toArray(new String[0]);
    }

    private File discDir() {
        File d = new File(getExternalFilesDir(null), "disc");
        if (!d.isDirectory() && !d.mkdirs()) Log.w(TAG, "cannot create " + d);
        return d;
    }

    private File findDisc() {
        File ptbr = new File(discDir(), br.saiyuki.tradutor.PtbrPatch.CUE);   // gravado pela SetupActivity
        if (ptbr.isFile()) return ptbr;
        File[] files = discDir().listFiles();
        if (files == null) return null;
        for (File f : files)
            if (f.getName().toLowerCase().endsWith(".cue")) return f;
        return null;
    }

    /* files/import/ is a drop folder (adb push, a file manager or USB): its
     * tree is moved over the data directory at start, so saves, memory
     * cards and save states from the PC version can be brought in even
     * though the folders the game created are private to the app. */
    private void importFiles() {
        File root = getExternalFilesDir(null);
        if (root == null) return;
        File in = new File(root, "import");
        if (in.isDirectory()) {
            moveTree(in, root);
            Log.i(TAG, "imported " + in);
        }
    }

    private static void moveTree(File src, File dst) {
        File[] children = src.listFiles();
        if (children != null) {
            for (File c : children) {
                File d = new File(dst, c.getName());
                if (c.isDirectory()) {
                    if (!d.isDirectory()) d.mkdirs();
                    moveTree(c, d);
                } else {
                    if (d.exists()) d.delete();
                    if (!c.renameTo(d)) {
                        try (InputStream i = new java.io.FileInputStream(c); OutputStream o = new FileOutputStream(d)) {
                            byte[] buf = new byte[1 << 16];
                            for (int n; (n = i.read(buf)) > 0; ) o.write(buf, 0, n);
                        } catch (IOException e) {
                            Log.w(TAG, "import " + c, e);
                        }
                        c.delete();
                    }
                }
            }
        }
        src.delete();
    }

    /* Copies assets/data once per installed version (lastUpdateTime). */
    private void installData() {
        File root = getExternalFilesDir(null);
        if (root == null) return;
        File stamp = new File(root, ".data_stamp");
        String want;
        try {
            PackageInfo pi = getPackageManager().getPackageInfo(getPackageName(), 0);
            want = Long.toString(pi.lastUpdateTime);
        } catch (Exception e) {
            want = "unknown";
        }
        if (want.equals(readText(stamp))) return;
        try {
            copyTree(getAssets(), "data", root);
            writeText(stamp, want);
        } catch (IOException e) {
            Log.e(TAG, "installing game data failed", e);
        }
    }

    private static void copyTree(AssetManager am, String path, File dst) throws IOException {
        String[] children = am.list(path);
        if (children == null || children.length == 0) {
            /* The player's mod choices survive updates: the shipped
             * state.toml is only a default for a fresh install. */
            if (path.endsWith("mods/state.toml") && dst.exists()) return;
            File parent = dst.getParentFile();
            if (parent != null) parent.mkdirs();
            try (InputStream in = am.open(path); OutputStream out = new FileOutputStream(dst)) {
                byte[] buf = new byte[1 << 16];
                for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
            }
            return;
        }
        if (!dst.isDirectory() && !dst.mkdirs()) throw new IOException("mkdir " + dst);
        for (String c : children) copyTree(am, path + "/" + c, new File(dst, c));
    }

    private static String readText(File f) {
        try (InputStream in = new java.io.FileInputStream(f)) {
            byte[] b = new byte[64];
            int n = in.read(b);
            return n > 0 ? new String(b, 0, n, "UTF-8") : "";
        } catch (IOException e) {
            return "";
        }
    }

    private static void writeText(File f, String s) throws IOException {
        try (OutputStream out = new FileOutputStream(f)) {
            out.write(s.getBytes("UTF-8"));
        }
    }
}
