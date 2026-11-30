"""Renders original ❤️‍🩹-style emotional edit Shorts (1080x1920, 30fps, 20s).

All visuals are procedural (no third-party footage); music is generated with
ElevenLabs Music. Usage: python3 render.py lonely|crush|ending [--preview]
"""
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS, DUR = 1080, 1920, 30, 20.0
N = int(FPS * DUR)
FONT_IT = "/usr/share/fonts/truetype/crosextra/Caladea-Italic.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
rng = np.random.default_rng(7)


# ---------------------------------------------------------------- helpers
def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def lerp(a, b, t):
    return a + (b - a) * t


def vgradient(top, bottom, h=H, w=W):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top = np.array(top, np.float32)[None, None]
    bottom = np.array(bottom, np.float32)[None, None]
    return np.broadcast_to(top + (bottom - top) * t, (h, w, 3)).copy()


yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = 1.0 - 0.62 * np.clip(
    ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.58)) ** 2, 0, 1
) ** 1.4
VIGNETTE = VIGNETTE[..., None].astype(np.float32)
GRAIN = [rng.normal(0, 9, (H, W, 1)).astype(np.float32) for _ in range(6)]


def bokeh_layer(n, colors, rmin, rmax, seed, blur=6):
    r = np.random.default_rng(seed)
    img = Image.new("RGB", (W, H), 0)
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x, y = r.uniform(-50, W + 50), r.uniform(-50, H * 0.75)
        rad = r.uniform(rmin, rmax)
        c = colors[r.integers(len(colors))]
        a = r.uniform(0.25, 0.8)
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=tuple(int(v * a) for v in c))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(blur)), np.float32)


def radial(cx, cy, r, color, power=2.0):
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    m = np.clip(1 - d, 0, 1) ** power
    return m[..., None] * np.array(color, np.float32)[None, None]


def heart_poly(cx, cy, s, steps=220):
    pts = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((cx + x * s, cy - y * s))
    return pts


def mended_heart(size=260, color=(214, 38, 64)):
    """Original 'mending heart' icon: red heart + diagonal bandage."""
    S = size * 4
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon(heart_poly(S / 2, S * 0.47, S / 36), fill=color + (255,))
    # highlight
    hl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(hl).ellipse([S * 0.24, S * 0.22, S * 0.42, S * 0.36], fill=(255, 255, 255, 70))
    img = Image.alpha_composite(img, hl.filter(ImageFilter.GaussianBlur(S * 0.02)))
    band = Image.new("RGBA", (int(S * 0.78), int(S * 0.2)), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    bw, bh = band.size
    bd.rounded_rectangle([0, 0, bw - 1, bh - 1], radius=bh // 2, fill=(244, 214, 178, 255))
    bd.rounded_rectangle([bw * 0.36, bh * 0.12, bw * 0.64, bh * 0.88], radius=bh // 6, fill=(250, 236, 214, 255))
    for i in range(3):
        for j in range(2):
            x, y = bw * (0.42 + i * 0.08), bh * (0.36 + j * 0.28)
            bd.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(205, 170, 135, 255))
    band = band.rotate(32, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(band, (int(S / 2 - band.width / 2), int(S * 0.45 - band.height / 2)))
    return img.resize((size, size), Image.LANCZOS)


HEART_ICON = mended_heart(230)


class Caption:
    """Lowercase serif caption with word-by-word soft reveal + glow."""

    def __init__(self, text, t0, t1, y, size=80, color=(250, 244, 240), accent=None, max_w=900):
        self.t0, self.t1, self.y, self.color, self.accent = t0, t1, y, color, accent
        self.font = ImageFont.truetype(FONT_IT, size)
        words = text.split()
        lines, cur = [], []
        for w in words:
            test = " ".join(cur + [w])
            if cur and self.font.getlength(test) > max_w:
                lines.append(cur)
                cur = [w]
            else:
                cur.append(w)
        lines.append(cur)
        self.layout = []  # (word, x, y, index)
        lh = int(size * 1.22)
        idx = 0
        top = y - lh * len(lines) / 2
        for li, line in enumerate(lines):
            lw = self.font.getlength(" ".join(line))
            x = (W - lw) / 2
            for w in line:
                self.layout.append((w, x, top + li * lh, idx))
                x += self.font.getlength(w + " ")
                idx += 1
        self.nwords = idx

    def draw(self, frame, t):
        if t < self.t0 or t > self.t1:
            return frame
        out_a = 1 - smooth((t - (self.t1 - 0.45)) / 0.45)
        layer = Image.new("L", (W, H), 0)
        tint = Image.new("RGB", (W, H), self.color)
        ld = ImageDraw.Draw(layer)
        td = ImageDraw.Draw(tint)
        span = min(0.16, max(0.07, (self.t1 - self.t0 - 1.4) / max(self.nwords, 1)))
        for w, x, y, i in self.layout:
            a = smooth((t - self.t0 - i * span) / 0.35) * out_a
            if a <= 0:
                continue
            rise = (1 - a) * 14
            ld.text((x, y + rise), w, font=self.font, fill=int(255 * a))
            if self.accent and w.strip(".,…").lower() in self.accent[0]:
                td.text((x, y + rise), w, font=self.font, fill=self.accent[1])
        glow = layer.filter(ImageFilter.GaussianBlur(14))
        f = Image.fromarray(frame)
        shadow = Image.new("RGB", (W, H), (0, 0, 0))
        f.paste(shadow, (0, 0), glow.point(lambda v: int(v * 0.75)))
        f.paste(tint, (0, 0), layer)
        return np.asarray(f)


def paste_icon(frame, icon, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0 or scale <= 0:
        return frame
    s = max(1, int(icon.width * scale))
    ic = icon.resize((s, s), Image.LANCZOS)
    if alpha < 1:
        ic.putalpha(ic.getchannel("A").point(lambda v: int(v * alpha)))
    f = Image.fromarray(frame)
    f.paste(ic, (int(cx - s / 2), int(cy - s / 2)), ic)
    return np.asarray(f)


def finish(arr, i, flash=0.0, zoom=1.0):
    """Grade + vignette + grain + optional flash and zoom. arr float32 HxWx3."""
    if zoom != 1.0:
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        cw, ch = W / zoom, H / zoom
        im = im.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
        arr = np.asarray(im, np.float32)
    arr = arr * VIGNETTE + GRAIN[i % len(GRAIN)]
    if flash > 0:
        arr = arr + (255 - arr) * flash
    return np.clip(arr, 0, 255).astype(np.uint8)


def flash_at(t, cuts, dur=0.18, peak=0.55):
    v = 0.0
    for c in cuts:
        if c <= t < c + dur:
            v = max(v, peak * (1 - (t - c) / dur))
    return v


def letterbox(frame, amount=0):
    return frame


# ---------------------------------------------------------------- video 1: lonely
def build_lonely():
    sky = vgradient((8, 12, 30), (18, 34, 52))
    bok = bokeh_layer(70, [(255, 170, 90), (120, 170, 255), (255, 90, 120), (255, 220, 150)], 8, 40, 3, 9)
    lamp_x, lamp_y = 720, 640
    ground_y = 1420
    static = Image.fromarray(np.clip(sky + bok * 0.55, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(static)
    # far buildings
    r = np.random.default_rng(11)
    x = -20
    while x < W:
        bw, bh = r.integers(90, 200), r.integers(260, 700)
        d.rectangle([x, ground_y - bh, x + bw, ground_y], fill=(10, 14, 26))
        for wy in range(int(ground_y - bh + 30), ground_y - 40, 46):
            for wx in range(int(x + 18), int(x + bw - 18), 34):
                if r.random() < 0.18:
                    d.rectangle([wx, wy, wx + 14, wy + 20], fill=(150, 110, 60))
        x += bw + r.integers(4, 30)
    # wet ground
    g = vgradient((14, 18, 28), (4, 6, 10), H - ground_y)
    static.paste(Image.fromarray(g.astype(np.uint8)), (0, ground_y))
    base = np.asarray(static, np.float32)
    # lamp cone + glow + reflection
    cone = Image.new("L", (W, H), 0)
    ImageDraw.Draw(cone).polygon([(lamp_x - 10, lamp_y + 20), (lamp_x + 10, lamp_y + 20), (lamp_x + 260, ground_y), (lamp_x - 300, ground_y)], fill=120)
    cone = np.asarray(cone.filter(ImageFilter.GaussianBlur(40)), np.float32)[..., None] / 255
    base = base + cone * np.array([255, 190, 120], np.float32) * 0.55
    base = base + radial(lamp_x, lamp_y + 10, 260, (255, 180, 100), 2.2) * 0.9
    base = base + radial(lamp_x - 20, ground_y + 40, 380, (255, 160, 90), 3) * 0.6
    refl = Image.new("L", (W, H), 0)
    ImageDraw.Draw(refl).rectangle([lamp_x - 22, ground_y + 10, lamp_x + 22, H], fill=110)
    refl = np.asarray(refl.filter(ImageFilter.GaussianBlur(18)), np.float32)[..., None] / 255
    base = base + refl * np.array([255, 170, 100], np.float32) * 0.6
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    # lamp post
    d.rectangle([lamp_x + 60, lamp_y, lamp_x + 72, ground_y + 8], fill=(6, 8, 12))
    d.rectangle([lamp_x - 6, lamp_y - 8, lamp_x + 72, lamp_y + 4], fill=(6, 8, 12))
    d.ellipse([lamp_x - 22, lamp_y - 4, lamp_x + 22, lamp_y + 22], fill=(255, 236, 200))
    # lone figure (hood, hands in pockets)
    fx, fy = 640, ground_y
    d.ellipse([fx - 30, fy - 380, fx + 30, fy - 316], fill=(5, 6, 9))
    d.polygon([(fx - 34, fy - 330), (fx + 34, fy - 330), (fx + 58, fy - 200), (fx + 48, fy - 150), (fx - 48, fy - 150), (fx - 58, fy - 200)], fill=(5, 6, 9))
    d.polygon([(fx - 46, fy - 152), (fx + 46, fy - 152), (fx + 34, fy), (fx + 8, fy), (fx, fy - 110), (fx - 8, fy), (fx - 34, fy)], fill=(5, 6, 9))
    # figure reflection
    refl_fig = im.crop((fx - 70, fy - 390, fx + 70, fy)).transpose(Image.FLIP_TOP_BOTTOM)
    rm = Image.new("L", refl_fig.size, 0)
    rm.paste(Image.linear_gradient("L").resize(refl_fig.size).point(lambda v: int((255 - v) * 0.45)))
    im.paste(refl_fig.filter(ImageFilter.GaussianBlur(3)), (fx - 70, fy), rm)
    base = np.asarray(im, np.float32)

    drops = rng.uniform(0, 1, (520, 4))  # x, y phase, speed, length
    caps = [
        Caption("nobody notices", 0.25, 4.0, 470, 92),
        Caption("how quiet you've become", 4.0, 8.0, 470, 88),
        Caption("you stopped telling people how you feel", 8.0, 12.4, 470, 84),
        Caption("because nobody ever really asked", 12.4, 16.4, 470, 84, accent=({"asked"}, (255, 190, 130))),
        Caption("still here. still healing.", 16.4, 20.0, 470, 92, accent=({"healing"}, (255, 120, 140))),
    ]
    cuts = [4.0, 8.0, 12.4, 16.4]

    def frame(i):
        t = i / FPS
        arr = base.copy()
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        rain = Image.new("L", (W, H), 0)
        rd = ImageDraw.Draw(rain)
        for x0, ph, sp, ln in drops:
            y = ((ph + t * (0.9 + sp * 0.8)) % 1.0) * (H + 200) - 100
            x = x0 * W + (y * 0.12)
            L = 30 + ln * 50
            rd.line([(x, y), (x + L * 0.12, y + L)], fill=int(60 + sp * 80), width=2)
        im.paste(Image.new("RGB", (W, H), (190, 205, 230)), (0, 0), rain)
        arr = np.asarray(im)
        for c in caps:
            arr = c.draw(arr, t)
        if t > 17.0:
            a = smooth((t - 17.0) / 0.6)
            arr = paste_icon(arr, HEART_ICON, W / 2, 610, 0.55 + 0.1 * a, a)
        z = 1.0 + 0.08 * (t / DUR)
        return finish(arr.astype(np.float32), i, flash_at(t, cuts, peak=0.35), z)

    return frame


# ---------------------------------------------------------------- video 2: crush
def build_crush():
    bg = vgradient((22, 6, 26), (6, 4, 14))
    bok = bokeh_layer(60, [(255, 80, 150), (190, 90, 255), (255, 150, 200)], 10, 48, 5, 10)
    base = bg + bok * 0.5
    PW, PH = 560, 1080
    px, py = (W - PW) // 2, 760
    glow = radial(W / 2, py + PH / 2, 820, (120, 140, 255), 2.4) * 0.45
    base = base + glow
    base = np.clip(base, 0, 255)
    f_small = ImageFont.truetype(FONT_SANS, 30)
    f_msg = ImageFont.truetype(FONT_SANS, 36)
    f_name = ImageFont.truetype(FONT_SANS_B, 36)
    f_seen = ImageFont.truetype(FONT_SANS, 24)

    def phone(t):
        im = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, PW - 1, PH - 1], radius=70, fill=(14, 14, 18, 255))
        d.rounded_rectangle([14, 14, PW - 15, PH - 15], radius=58, fill=(10, 10, 16, 255))
        d.rounded_rectangle([PW / 2 - 70, 30, PW / 2 + 70, 66], radius=18, fill=(0, 0, 0, 255))
        d.text((60, 32), "3:07", font=f_small, fill=(235, 235, 240))
        d.text((PW - 140, 32), "▮▮▮ 12%", font=ImageFont.truetype(FONT_SANS, 22), fill=(235, 90, 90))
        d.line([(30, 160), (PW - 30, 160)], fill=(40, 40, 52), width=2)
        d.ellipse([PW / 2 - 34, 84, PW / 2 + 34, 152], fill=(70, 50, 90))
        d.text((PW / 2, 118), "♡", font=f_name, fill=(255, 170, 200), anchor="mm")
        d.text((PW / 2, 190), "them", font=f_name, fill=(240, 240, 245), anchor="mm")

        def bubble(y, text, mine):
            tw = f_msg.getlength(text)
            if mine:
                x1 = PW - 40
                d.rounded_rectangle([x1 - tw - 52, y, x1, y + 72], radius=34, fill=(70, 110, 255))
                d.text((x1 - tw - 26, y + 16), text, font=f_msg, fill=(255, 255, 255))
            else:
                d.rounded_rectangle([40, y, 40 + tw + 52, y + 72], radius=34, fill=(44, 44, 56))
                d.text((66, y + 16), text, font=f_msg, fill=(235, 235, 240))

        bubble(300, "goodnight", False)
        bubble(390, "night :)", True)
        d.text((PW / 2, 500), "— 2 weeks later —", font=f_seen, fill=(120, 120, 140), anchor="mm")
        # typing sequence
        seq = [(7.9, ""), (8.1, "i"), (8.25, "i "), (8.4, "i m"), (8.5, "i mi"), (8.6, "i mis"), (8.75, "i miss"),
               (8.9, "i miss "), (9.05, "i miss y"), (9.15, "i miss yo"), (9.3, "i miss you"),
               (10.2, "i miss yo"), (10.3, "i miss y"), (10.4, "i miss "), (10.5, "i miss"), (10.6, "i mis"),
               (10.7, "i mi"), (10.8, "i m"), (10.9, "i "), (11.0, "i"), (11.1, ""), (11.4, "h"), (11.55, "he"), (11.7, "hey")]
        typed = ""
        for ts, s in seq:
            if t >= ts:
                typed = s
        sent = t >= 12.1
        if sent:
            bubble(560, "hey", True)
            if t >= 13.0:
                d.text((PW - 44, 650), "Seen 3:07 AM", font=f_seen, fill=(150, 150, 170), anchor="ra")
            typed = ""
        # input bar
        d.rounded_rectangle([30, PH - 130, PW - 30, PH - 60], radius=35, outline=(70, 70, 90), width=3, fill=(18, 18, 26))
        if typed:
            d.text((62, PH - 113), typed, font=f_msg, fill=(240, 240, 245))
            cx = 62 + f_msg.getlength(typed) + 4
        else:
            d.text((62, PH - 113), "Message…", font=f_msg, fill=(100, 100, 120))
            cx = 60
        if (int(t * 2.2) % 2 == 0) and not sent:
            d.rectangle([cx, PH - 112, cx + 3, PH - 76], fill=(120, 160, 255))
        return im

    caps = [
        Caption("what if your crush could feel everything you feel…", 0.2, 4.6, 380, 86, accent=({"everything"}, (255, 120, 170))),
        Caption("every 3am overthink", 4.6, 7.8, 400, 90),
        Caption("every text you typed and deleted", 7.8, 12.0, 400, 86, accent=({"deleted"}, (255, 120, 170))),
        Caption("every song that's secretly about them", 12.0, 15.6, 400, 86),
        Caption("they'd never leave you on seen again", 15.6, 20.0, 380, 90, accent=({"seen"}, (255, 120, 170))),
    ]
    cuts = [4.6, 7.8, 12.0, 15.6]

    def frame(i):
        t = i / FPS
        # heartbeat pulse at 75 bpm (double thump)
        beat = (t * 75 / 60) % 1.0
        pulse = math.exp(-((beat - 0.0) ** 2) / 0.002) + 0.6 * math.exp(-((beat - 0.18) ** 2) / 0.002)
        arr = base * (1 + 0.06 * pulse)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        ph = phone(t)
        drift = math.sin(t * 0.7) * 8
        im.alpha_composite(ph, (px, int(py + drift)))
        arr = np.asarray(im.convert("RGB"))
        for c in caps:
            arr = c.draw(arr, t)
        if t > 16.8:
            a = smooth((t - 16.8) / 0.5)
            arr = paste_icon(arr, HEART_ICON, W / 2, 610, (0.5 + 0.05 * pulse) * (0.6 + 0.4 * a), a)
        z = 1.0 + 0.05 * (t / DUR) + (0.012 * pulse if t > 15.6 else 0)
        return finish(arr.astype(np.float32), i, flash_at(t, cuts, peak=0.4), z)

    return frame


# ---------------------------------------------------------------- video 3: bad ending -> healing
def build_ending():
    night = vgradient((6, 6, 18), (24, 12, 40))
    dawn = vgradient((44, 36, 96), (236, 128, 118))
    stars = np.zeros((H, W, 3), np.float32)
    r = np.random.default_rng(21)
    for _ in range(260):
        x, y = r.integers(0, W), r.integers(0, int(H * 0.7))
        stars[y:y + 2, x:x + 2] = r.uniform(120, 255)
    stars = np.asarray(Image.fromarray(stars.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) * 1.6
    sun = radial(W / 2, H * 1.02, 900, (255, 150, 110), 1.8) * 0.45

    # heart halves split by a jagged crack
    S = 640
    hcx, hcy = W / 2, 1060
    heart = Image.new("L", (S, S), 0)
    ImageDraw.Draw(heart).polygon(heart_poly(S / 2, S * 0.47, S / 36), fill=255)
    crack = [(S * 0.5, S * 0.18), (S * 0.44, S * 0.32), (S * 0.56, S * 0.44), (S * 0.46, S * 0.58), (S * 0.54, S * 0.7), (S * 0.5, S * 0.86)]
    left = Image.new("L", (S, S), 0)
    ImageDraw.Draw(left).polygon([(0, 0), (S * 0.5, 0)] + crack + [(S * 0.5, S), (0, S)], fill=255)
    from PIL import ImageChops
    red = Image.new("RGBA", (S, S), (210, 32, 60, 255))
    shade = Image.linear_gradient("L").resize((S, S)).point(lambda v: int(v * 0.35))
    red.paste((120, 10, 30, 255), (0, 0), shade)
    hl = Image.new("L", (S, S), 0)
    ImageDraw.Draw(hl).ellipse([S * 0.22, S * 0.2, S * 0.42, S * 0.36], fill=80)
    red.paste((255, 255, 255, 255), (0, 0), hl.filter(ImageFilter.GaussianBlur(14)))
    lm = ImageChops.multiply(heart, left)
    rm = ImageChops.subtract(heart, left)
    L_half, R_half = red.copy(), red.copy()
    L_half.putalpha(lm)
    R_half.putalpha(rm)
    big_icon = mended_heart(S)

    embers = r.uniform(0, 1, (90, 4))
    caps = [
        Caption("not every love story gets a good ending", 0.2, 4.2, 400, 86),
        Caption("some just leave you in pieces", 4.2, 8.2, 400, 88, accent=({"pieces"}, (255, 110, 130))),
        Caption("and teach you how to hold yourself", 8.2, 12.2, 400, 86),
        Caption("the way you used to hold them", 12.2, 16.0, 400, 86),
        Caption("bad ending. better beginning.", 16.0, 20.0, 400, 94, max_w=600, accent=({"beginning."}, (255, 200, 150))),
    ]
    cuts = [4.2, 8.2, 12.2, 16.0]

    def frame(i):
        t = i / FPS
        k = smooth((t - 9.0) / 10.0)
        arr = night * (1 - k) + dawn * k + stars * (1 - k) + sun * k
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        # heart state
        if t < 4.2:
            sep, rot, shake = 0.0, 0.0, 0.0
        elif t < 8.2:
            p = smooth((t - 4.2) / 0.5)
            sep, rot = 70 * p + 6 * math.sin(t * 2), 9 * p
            shake = 14 * max(0, 1 - (t - 4.2) / 0.4)
        elif t < 15.4:
            p = smooth((t - 8.2) / 7.2)
            sep, rot, shake = lerp(70, 0, p), lerp(9, 0, p), 0.0
        else:
            sep, rot, shake = 0.0, 0.0, 0.0
        sx = shake * math.sin(t * 90)
        breath = 1 + 0.015 * math.sin(t * 2.4)
        glow_a = smooth((t - 15.6) / 1.2)
        if glow_a > 0:
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(g).ellipse([hcx - 380, hcy - 360, hcx + 380, hcy + 380], fill=(255, 150, 140, int(110 * glow_a)))
            im.alpha_composite(g.filter(ImageFilter.GaussianBlur(90)))
        if t < 15.9:
            for half, dirn in ((L_half, -1), (R_half, 1)):
                hh = half.rotate(-rot * dirn, resample=Image.BICUBIC, center=(S / 2, S * 0.86))
                if breath != 1:
                    s2 = int(S * breath)
                    hh = hh.resize((s2, s2), Image.BICUBIC)
                im.alpha_composite(hh, (int(hcx - hh.width / 2 + dirn * sep + sx), int(hcy - hh.height / 2)))
        else:
            pop = 1 + 0.12 * math.exp(-(t - 15.9) * 5) * math.cos((t - 15.9) * 18)
            s2 = int(S * breath * pop)
            ic = big_icon.resize((s2, s2), Image.LANCZOS)
            im.alpha_composite(ic, (int(hcx - s2 / 2), int(hcy - s2 / 2)))
        # rising embers
        ed = ImageDraw.Draw(im)
        for x0, ph, sp, sz in embers:
            y = H - ((ph + t * (0.03 + sp * 0.05)) % 1.0) * H
            x = x0 * W + math.sin(t * (0.5 + sp) + ph * 9) * 30
            rr = 2 + sz * 4
            ed.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, int(170 + 60 * k), 130, int(90 + 120 * sz)))
        arr = np.asarray(im.convert("RGB"))
        for c in caps:
            arr = c.draw(arr, t)
        fl = flash_at(t, cuts, peak=0.35) + (0.6 * max(0, 1 - (t - 15.9) / 0.35) if t >= 15.9 else 0)
        return finish(arr.astype(np.float32), i, min(fl, 0.8), 1.0 + 0.06 * (t / DUR))

    return frame


BUILDERS = {"lonely": build_lonely, "crush": build_crush, "ending": build_ending}
MUSIC = {"lonely": "lonely.mp3", "crush": "crush.mp3", "ending": "heal.mp3"}


def main():
    name = sys.argv[1]
    frame = BUILDERS[name]()
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    if "--preview" in sys.argv:
        for t in [1.5, 3.0, 6.0, 9.5, 13.5, 17.5, 19.0]:
            Image.fromarray(frame(int(t * FPS))).resize((540, 960)).save(out / f"prev_{name}_{t:04.1f}.jpg", quality=85)
        return
    music = ROOT / "music" / MUSIC[name]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(music), "-filter:a", f"afade=t=in:d=0.3,afade=t=out:st={DUR - 1.6}:d=1.6,loudnorm=I=-14:TP=-1.5",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-t", str(DUR), "-movflags", "+faststart", str(out / f"{name}.mp4")]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(N):
        p.stdin.write(frame(i).tobytes())
    p.stdin.close()
    p.wait()
    print("done", name)


if __name__ == "__main__":
    main()
