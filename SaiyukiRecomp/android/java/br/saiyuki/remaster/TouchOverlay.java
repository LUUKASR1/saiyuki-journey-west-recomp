package br.saiyuki.remaster;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Typeface;
import android.hardware.input.InputManager;
import android.os.Handler;
import android.os.Looper;
import android.util.SparseIntArray;
import android.view.HapticFeedbackConstants;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;

/**
 * On-screen PlayStation controller for phones without a physical one.
 *
 * Drawn over the game in the style of its windows (navy, gold frame, cream
 * marks). The pressed buttons go to the runtime as P1's pad word
 * (nativeSetPad, active low, PSX bit order); -1 hands P1 back to physical
 * controllers. Shown only while no gamepad is connected, unless files/touch.txt
 * says "on" (always) or "off" (never).
 *
 * Controls: D-pad (8 directions, slide between them), triangle/circle/cross/
 * square (slide between them), L1/L2/R1/R2, Select, Start and MENU
 * (Select+L3, the game menu shortcut).
 */
public class TouchOverlay extends View implements InputManager.InputDeviceListener {
    static native void nativeSetPad(int word);

    /* PSX pad bits (pressed = bit cleared in the word). */
    static final int SELECT = 0x0001, L3 = 0x0002, START = 0x0008, UP = 0x0010, RIGHT = 0x0020,
            DOWN = 0x0040, LEFT = 0x0080, L2 = 0x0100, R2 = 0x0200, L1 = 0x0400, R1 = 0x0800,
            TRI = 0x1000, CIRCLE = 0x2000, CROSS = 0x4000, SQUARE = 0x8000;

    private static final int C_PANEL = 0x660E1534, C_PANEL_ON = 0xD05A4718, C_GOLD = 0xB0C9A24A,
            C_GOLD_ON = 0xFFF6DC8E, C_TEXT = 0xD0F4ECD8;

    private final InputManager inputs;
    private final String mode;           /* auto | on | off */
    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint line = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint text = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final SparseIntArray pointerBits = new SparseIntArray();
    private final SparseIntArray pointerZone = new SparseIntArray(); /* 1 dpad, 2 face, 3 single */
    private int held;                    /* pressed bits */
    private int sent = Integer.MIN_VALUE;
    private boolean active;

    /* Layout (pixels), computed in onSizeChanged. */
    private float dpadX, dpadY, dpadR, faceX, faceY, faceStep, faceR;
    private final RectF rL1 = new RectF(), rL2 = new RectF(), rR1 = new RectF(), rR2 = new RectF(),
            rSelect = new RectF(), rStart = new RectF(), rMenu = new RectF();

    public TouchOverlay(Context ctx, File settingsDir) {
        super(ctx);
        inputs = (InputManager) ctx.getSystemService(Context.INPUT_SERVICE);
        mode = readMode(new File(settingsDir, "touch.txt"));
        line.setStyle(Paint.Style.STROKE);
        text.setColor(C_TEXT);
        text.setTextAlign(Paint.Align.CENTER);
        text.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));
        setFocusable(false);
        /* The window's system UI flags are the union of its views': keep the
         * game's immersive full screen while this view is shown. */
        setSystemUiVisibility(SYSTEM_UI_FLAG_FULLSCREEN | SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | SYSTEM_UI_FLAG_IMMERSIVE_STICKY | SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | SYSTEM_UI_FLAG_LAYOUT_STABLE);
        if (inputs != null) inputs.registerInputDeviceListener(this, new Handler(Looper.getMainLooper()));
        updateActive();
    }

    private static String readMode(File f) {
        if (!f.isFile()) return "auto";
        try (BufferedReader r = new BufferedReader(new FileReader(f))) {
            String l = r.readLine();
            l = l == null ? "" : l.trim().toLowerCase();
            return l.equals("on") || l.equals("off") ? l : "auto";
        } catch (Exception e) {
            return "auto";
        }
    }

    private boolean gamepadConnected() {
        if (inputs == null) return false;
        for (int id : inputs.getInputDeviceIds()) {
            InputDevice d = inputs.getInputDevice(id);
            if (d == null || d.isVirtual()) continue;
            int s = d.getSources();
            if ((s & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD
                    || (s & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK) return true;
        }
        return false;
    }

    private void updateActive() {
        boolean on = mode.equals("on") || (mode.equals("auto") && !gamepadConnected());
        active = on;
        setVisibility(on ? VISIBLE : GONE);
        if (!on) {
            pointerBits.clear(); pointerZone.clear(); held = 0;
        }
        send();
    }

    private void send() {
        int word = active ? (~held & 0xFFFF) : -1;
        if (word == sent) return;
        sent = word;
        try {
            nativeSetPad(word);
        } catch (UnsatisfiedLinkError e) {
            /* libmain not loaded yet: the next change sends it again. */
            sent = Integer.MIN_VALUE;
        }
    }

    /** Sends the current state again (after the native library loads). */
    public void resend() {
        sent = Integer.MIN_VALUE;
        send();
    }

    @Override public void onInputDeviceAdded(int id) { updateActive(); }
    @Override public void onInputDeviceRemoved(int id) { updateActive(); }
    @Override public void onInputDeviceChanged(int id) { updateActive(); }

    @Override
    protected void onSizeChanged(int w, int h, int ow, int oh) {
        float u = Math.min(h, w * 9f / 16f);          /* the short side, landscape */
        dpadR = u * 0.16f;
        dpadX = dpadR + u * 0.07f;
        dpadY = h - dpadR - u * 0.09f;
        faceStep = u * 0.115f;
        faceR = u * 0.068f;
        faceX = w - faceStep - faceR - u * 0.07f;
        faceY = dpadY;
        float bw = u * 0.2f, bh = u * 0.085f, m = u * 0.04f;
        rL2.set(m, m, m + bw, m + bh);
        rL1.set(m, m + bh + m * 0.6f, m + bw, m + 2 * bh + m * 0.6f);
        rR2.set(w - m - bw, m, w - m, m + bh);
        rR1.set(w - m - bw, m + bh + m * 0.6f, w - m, m + 2 * bh + m * 0.6f);
        float sw = u * 0.16f, sh = u * 0.07f;
        rSelect.set(w / 2f - sw - m * 0.5f, h - m - sh, w / 2f - m * 0.5f, h - m);
        rStart.set(w / 2f + m * 0.5f, h - m - sh, w / 2f + sw + m * 0.5f, h - m);
        rMenu.set(w / 2f - sw / 2f, m * 0.5f, w / 2f + sw / 2f, m * 0.5f + sh);
        line.setStrokeWidth(Math.max(2f, u * 0.006f));
        text.setTextSize(u * 0.045f);
    }

    /* ---- hit testing -------------------------------------------------- */

    private int dpadBits(float x, float y) {
        float dx = x - dpadX, dy = y - dpadY;
        double d = Math.hypot(dx, dy);
        if (d < dpadR * 0.22f || d > dpadR * 1.7f) return 0;
        double a = Math.toDegrees(Math.atan2(dy, dx));   /* 0 right, 90 down */
        int sector = (int) Math.floor(((a + 360 + 22.5) % 360) / 45);
        switch (sector) {
            case 0: return RIGHT;
            case 1: return RIGHT | DOWN;
            case 2: return DOWN;
            case 3: return DOWN | LEFT;
            case 4: return LEFT;
            case 5: return LEFT | UP;
            case 6: return UP;
            default: return UP | RIGHT;
        }
    }

    private boolean inDpad(float x, float y) {
        return Math.hypot(x - dpadX, y - dpadY) <= dpadR * 1.35f;
    }

    private int faceBits(float x, float y, boolean start) {
        float dx = x - faceX, dy = y - faceY;
        double d = Math.hypot(dx, dy);
        if (d > faceStep + faceR * (start ? 1.5f : 2.2f)) return 0;
        if (d < faceStep * 0.45f) return 0;
        if (Math.abs(dx) > Math.abs(dy)) return dx > 0 ? CIRCLE : SQUARE;
        return dy > 0 ? CROSS : TRI;
    }

    private int singleBits(float x, float y) {
        float pad = text.getTextSize() * 0.4f;
        if (grow(rL1, pad).contains(x, y)) return L1;
        if (grow(rL2, pad).contains(x, y)) return L2;
        if (grow(rR1, pad).contains(x, y)) return R1;
        if (grow(rR2, pad).contains(x, y)) return R2;
        if (grow(rSelect, pad).contains(x, y)) return SELECT;
        if (grow(rStart, pad).contains(x, y)) return START;
        if (grow(rMenu, pad).contains(x, y)) return SELECT | L3;
        return 0;
    }

    private final RectF tmp = new RectF();
    private RectF grow(RectF r, float p) {
        tmp.set(r.left - p, r.top - p, r.right + p, r.bottom + p);
        return tmp;
    }

    /* ---- touch -------------------------------------------------------- */

    private boolean pointerDown(int id, float x, float y) {
        int zone, bits;
        if (inDpad(x, y)) { zone = 1; bits = dpadBits(x, y); }
        else if ((bits = faceBits(x, y, true)) != 0) zone = 2;
        else if ((bits = singleBits(x, y)) != 0) zone = 3;
        else return false;
        pointerZone.put(id, zone);
        pointerBits.put(id, bits);
        if (bits != 0) performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
        return true;
    }

    private void pointerMove(int id, float x, float y) {
        int zone = pointerZone.get(id, 0);
        int bits;
        if (zone == 1) bits = dpadBits(x, y);
        else if (zone == 2) bits = faceBits(x, y, false);
        else return;                      /* shoulder/start/select: held until lifted */
        int old = pointerBits.get(id, 0);
        if (bits != old) {
            pointerBits.put(id, bits);
            if (bits != 0 && zone == 2) performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
        }
    }

    private void recompute() {
        int h = 0;
        for (int i = 0; i < pointerBits.size(); i++) h |= pointerBits.valueAt(i);
        if (h != held) {
            held = h;
            send();
            invalidate();
        }
    }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (!active) return false;
        int action = e.getActionMasked();
        int idx = e.getActionIndex();
        boolean handled = true;
        switch (action) {
            case MotionEvent.ACTION_DOWN:
            case MotionEvent.ACTION_POINTER_DOWN:
                handled = pointerDown(e.getPointerId(idx), e.getX(idx), e.getY(idx));
                if (!handled && action == MotionEvent.ACTION_DOWN) return false;
                break;
            case MotionEvent.ACTION_MOVE:
                for (int i = 0; i < e.getPointerCount(); i++)
                    pointerMove(e.getPointerId(i), e.getX(i), e.getY(i));
                break;
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_POINTER_UP:
                pointerBits.delete(e.getPointerId(idx));
                pointerZone.delete(e.getPointerId(idx));
                break;
            case MotionEvent.ACTION_CANCEL:
                pointerBits.clear(); pointerZone.clear();
                break;
            default:
                break;
        }
        recompute();
        return true;
    }

    /* ---- drawing ------------------------------------------------------ */

    private void panel(boolean on) {
        fill.setStyle(Paint.Style.FILL);
        fill.setColor(on ? C_PANEL_ON : C_PANEL);
        line.setColor(on ? C_GOLD_ON : C_GOLD);
    }

    private void pill(Canvas c, RectF r, String label, boolean on) {
        panel(on);
        float rad = r.height() / 2f;
        c.drawRoundRect(r, rad, rad, fill);
        c.drawRoundRect(r, rad, rad, line);
        Paint.FontMetrics fm = text.getFontMetrics();
        c.drawText(label, r.centerX(), r.centerY() - (fm.ascent + fm.descent) / 2f, text);
    }

    private void faceButton(Canvas c, float x, float y, int bit) {
        boolean on = (held & bit) != 0;
        panel(on);
        c.drawCircle(x, y, faceR, fill);
        c.drawCircle(x, y, faceR, line);
        Paint mark = new Paint(line);
        mark.setColor(on ? C_GOLD_ON : C_TEXT);
        mark.setStrokeWidth(line.getStrokeWidth() * 1.6f);
        float s = faceR * 0.45f;
        switch (bit) {
            case TRI: {
                Path p = new Path();
                p.moveTo(x, y - s);
                p.lineTo(x + s * 0.95f, y + s * 0.65f);
                p.lineTo(x - s * 0.95f, y + s * 0.65f);
                p.close();
                c.drawPath(p, mark);
                break;
            }
            case CIRCLE: c.drawCircle(x, y, s * 0.9f, mark); break;
            case CROSS:
                c.drawLine(x - s * 0.8f, y - s * 0.8f, x + s * 0.8f, y + s * 0.8f, mark);
                c.drawLine(x - s * 0.8f, y + s * 0.8f, x + s * 0.8f, y - s * 0.8f, mark);
                break;
            default: c.drawRect(x - s * 0.75f, y - s * 0.75f, x + s * 0.75f, y + s * 0.75f, mark); break;
        }
    }

    private void dpadArm(Canvas c, float dx, float dy, int bit) {
        boolean on = (held & bit) != 0;
        float a = dpadR * 0.34f;          /* half width of an arm */
        float far = dpadR, near = dpadR * 0.3f;
        RectF r = new RectF();
        if (dx != 0) r.set(dpadX + Math.min(dx * near, dx * far), dpadY - a, dpadX + Math.max(dx * near, dx * far), dpadY + a);
        else r.set(dpadX - a, dpadY + Math.min(dy * near, dy * far), dpadX + a, dpadY + Math.max(dy * near, dy * far));
        panel(on);
        c.drawRoundRect(r, a * 0.35f, a * 0.35f, fill);
        c.drawRoundRect(r, a * 0.35f, a * 0.35f, line);
        /* arrow */
        Paint mark = new Paint(Paint.ANTI_ALIAS_FLAG);
        mark.setColor(on ? C_GOLD_ON : C_TEXT);
        float cx = r.centerX() + dx * a * 0.15f, cy = r.centerY() + dy * a * 0.15f, s = a * 0.45f;
        Path p = new Path();
        p.moveTo(cx + dx * s, cy + dy * s);
        p.lineTo(cx - dx * s * 0.6f + dy * s, cy - dy * s * 0.6f + dx * s);
        p.lineTo(cx - dx * s * 0.6f - dy * s, cy - dy * s * 0.6f - dx * s);
        p.close();
        c.drawPath(p, mark);
    }

    @Override
    protected void onDraw(Canvas c) {
        if (!active) return;
        panel(false);
        fill.setColor(0x400E1534);
        c.drawCircle(dpadX, dpadY, dpadR * 1.12f, fill);
        dpadArm(c, 0, -1, UP);
        dpadArm(c, 1, 0, RIGHT);
        dpadArm(c, 0, 1, DOWN);
        dpadArm(c, -1, 0, LEFT);
        faceButton(c, faceX, faceY - faceStep, TRI);
        faceButton(c, faceX + faceStep, faceY, CIRCLE);
        faceButton(c, faceX, faceY + faceStep, CROSS);
        faceButton(c, faceX - faceStep, faceY, SQUARE);
        pill(c, rL2, "L2", (held & L2) != 0);
        pill(c, rL1, "L1", (held & L1) != 0);
        pill(c, rR2, "R2", (held & R2) != 0);
        pill(c, rR1, "R1", (held & R1) != 0);
        pill(c, rSelect, "SELECT", (held & SELECT) != 0 && (held & L3) == 0);
        pill(c, rStart, "START", (held & START) != 0);
        pill(c, rMenu, "MENU", (held & L3) != 0);
    }

    @Override
    protected void onDetachedFromWindow() {
        if (inputs != null) inputs.unregisterInputDeviceListener(this);
        super.onDetachedFromWindow();
    }
}
