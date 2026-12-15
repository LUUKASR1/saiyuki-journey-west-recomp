"""Saiyuki: Journey West - HD scenery textures (Real-ESRGAN x4).

    python -I saiyuki_scenehd.py <out_dir> <dumps_dir> [<dumps_dir> ...]
        [--exclude <replacements_dir>] [--alpha-list <file>] [--esrgan <exe>]
        [--model realesrgan-x4plus] [--only-new]

Reads texture dumps (psxrecomp HD texture pack, DuckStation names) and writes
<out_dir>/<same name>.png at 4x. The name is the texture's identity (hash of
its VRAM words and palette), so it is kept as it is.

Chosen as scenery:
  - opaque dumps (at least 97% occupied texels): ground, walls, wood, rock;
  - partly transparent dumps listed in --alpha-list (one stem per line:
    trees, bushes); others (characters, effects, HUD, text) are skipped.
Skipped: names present in --exclude (the HUD pack) and dumps under 4 texels.

Per texture: transparent texels filled from neighbours, padded (wrap when
the texture tiles, mirror otherwise), Real-ESRGAN x4, cropped, the original
local colors restored (low frequencies of a bicubic enlargement, so the
AI adds detail but not a new palette), and the alpha classes rebuilt:
cutout edges from a smoothed mask, STP texels (alpha 143) kept.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageFilter

SCALE = 4
PAD = 8


def occupied_fraction(im):
    a = im.getchannel("A")
    hist = a.histogram()
    occ = sum(hist[128:])
    return occ / float(im.width * im.height)


def fill_transparent(im):
    """RGB of cutout texels taken from occupied neighbours (no dark halos)."""
    rgb = im.convert("RGB")
    mask = im.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    if mask.getextrema()[0] == 255:
        return rgb
    cur = rgb
    m = mask
    for _ in range(max(im.size)):
        if m.getextrema()[0] == 255:
            break
        # Average of occupied neighbours: blur colors and mask, divide.
        prem = Image.composite(cur, Image.new("RGB", cur.size), m)
        bl = prem.filter(ImageFilter.BoxBlur(1))
        mb = m.filter(ImageFilter.BoxBlur(1))
        px_b = bl.load(); px_m = mb.load(); px_c = cur.load(); px_o = m.load()
        out = cur.copy(); po = out.load()
        newm = m.copy(); pn = newm.load()
        w, h = cur.size
        for y in range(h):
            for x in range(w):
                if px_o[x, y] == 0 and px_m[x, y] > 0:
                    k = px_m[x, y] / 255.0
                    r, g, b = px_b[x, y]
                    po[x, y] = (min(255, int(r / k)), min(255, int(g / k)), min(255, int(b / k)))
                    pn[x, y] = 255
        cur, m = out, newm
    return cur


def tiles(rgb):
    """True when opposite edges continue each other like inner columns do."""
    w, h = rgb.size
    if w < 8 or h < 8:
        return False
    px = rgb.load()

    def diff(a, b):
        return sum(abs(a[i] - b[i]) for i in range(3))

    inner = edge = 0
    for y in range(h):
        inner += diff(px[w // 2, y], px[w // 2 + 1, y])
        edge += diff(px[0, y], px[w - 1, y])
    for x in range(w):
        inner += diff(px[x, h // 2], px[x, h // 2 + 1])
        edge += diff(px[x, 0], px[x, h - 1])
    return edge <= inner * 1.6 + 1


def pad(rgb, wrap):
    w, h = rgb.size
    big = Image.new("RGB", (w + 2 * PAD, h + 2 * PAD))
    if wrap:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                big.paste(rgb, (PAD + dx * w, PAD + dy * h))
        return big
    fx = rgb.transpose(Image.FLIP_LEFT_RIGHT)
    fy = rgb.transpose(Image.FLIP_TOP_BOTTOM)
    fxy = fx.transpose(Image.FLIP_TOP_BOTTOM)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            src = rgb if dx == 0 and dy == 0 else fxy if dx and dy else fx if dx else fy
            big.paste(src, (PAD + dx * w, PAD + dy * h))
    return big


def restore_colors(esr, orig_rgb):
    """esr + blur(bicubic(orig) - esr): the AI's detail on the game's colors."""
    up = orig_rgb.resize(esr.size, Image.BICUBIC)
    radius = SCALE * 1.5
    lo_up = up.filter(ImageFilter.GaussianBlur(radius))
    lo_esr = esr.filter(ImageFilter.GaussianBlur(radius))
    # esr - lo_esr + lo_up, done per channel with offsets to stay in 0..255
    pe = esr.load(); pl = lo_esr.load(); pu = lo_up.load()
    out = Image.new("RGB", esr.size); po = out.load()
    w, h = esr.size
    for y in range(h):
        for x in range(w):
            e = pe[x, y]; l = pl[x, y]; u = pu[x, y]
            po[x, y] = tuple(max(0, min(255, e[i] - l[i] + u[i])) for i in range(3))
    return out


def rebuild_alpha(orig, rgb_up):
    w, h = orig.size
    a = orig.getchannel("A")
    if a.getextrema()[0] >= 128 and a.getextrema()[1] == 255:
        return rgb_up.convert("RGBA")  # fully opaque, ordinary
    occ = a.point(lambda v: 255 if v >= 128 else 0)
    soft = occ.resize(rgb_up.size, Image.BICUBIC).point(lambda v: 255 if v >= 128 else 0)
    cls = a.resize(rgb_up.size, Image.NEAREST)  # 255 / 143 (STP) / 0
    pc = cls.load(); ps = soft.load()
    out = rgb_up.convert("RGBA"); po = out.load()
    W, H = rgb_up.size
    for y in range(H):
        for x in range(W):
            if ps[x, y] == 0:
                po[x, y] = (0, 0, 0, 0)
            else:
                c = pc[x, y]
                if c < 128:  # edge grown by the smooth mask: nearest class
                    c = 255
                r, g, b, _ = po[x, y]
                po[x, y] = (r, g, b, c)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("dumps", nargs="+")
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--alpha-list")
    ap.add_argument("--esrgan", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ext", "realesrgan", "realesrgan-ncnn-vulkan.exe"))
    ap.add_argument("--model", default="realesrgan-x4plus")
    ap.add_argument("--only-new", action="store_true")
    args = ap.parse_args()

    skip = set()
    for d in args.exclude:
        for root, _, files in os.walk(d):
            skip.update(f for f in files if f.lower().endswith(".png"))
    alpha_ok = set()
    if args.alpha_list and os.path.exists(args.alpha_list):
        for line in open(args.alpha_list, encoding="utf-8"):
            line = line.split("#")[0].strip()
            if line:
                alpha_ok.add(line if line.endswith(".png") else line + ".png")

    chosen = {}
    for d in args.dumps:
        for f in sorted(os.listdir(d)):
            if not f.endswith(".png") or f in skip or f in chosen:
                continue
            if args.only_new and os.path.exists(os.path.join(args.out, f)):
                continue
            im = Image.open(os.path.join(d, f)).convert("RGBA")
            if im.width < 4 or im.height < 4:
                continue
            if occupied_fraction(im) >= 0.97 or f in alpha_ok:
                chosen[f] = im
    print("scenery textures:", len(chosen))
    if not chosen:
        return 0

    os.makedirs(args.out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="sy_scenehd_")
    try:
        src_dir = os.path.join(tmp, "in"); dst_dir = os.path.join(tmp, "out")
        os.makedirs(src_dir); os.makedirs(dst_dir)
        meta = {}
        for i, (f, im) in enumerate(chosen.items()):
            rgb = fill_transparent(im)
            wrap = occupied_fraction(im) >= 0.999 and tiles(rgb)
            pad(rgb, wrap).save(os.path.join(src_dir, "%04d.png" % i))
            meta["%04d.png" % i] = (f, im, rgb)
        r = subprocess.run([args.esrgan, "-i", src_dir, "-o", dst_dir, "-n", args.model,
                            "-s", str(SCALE), "-f", "png"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode != 0:
            print("Real-ESRGAN failed:", r.returncode)
            return 1
        done = 0
        for key, (f, im, rgb) in meta.items():
            p = os.path.join(dst_dir, key)
            if not os.path.exists(p):
                print("missing output:", f)
                continue
            esr = Image.open(p).convert("RGB")
            w, h = im.size
            esr = esr.crop((PAD * SCALE, PAD * SCALE, (PAD + w) * SCALE, (PAD + h) * SCALE))
            esr = restore_colors(esr, rgb)
            rebuild_alpha(im, esr).save(os.path.join(args.out, f), optimize=True)
            done += 1
        print("written:", done, "->", args.out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
