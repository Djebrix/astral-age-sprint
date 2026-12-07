# SPDX-License-Identifier: MIT
"""Make the Astral Age Sprint video (60 s, vertical 1080x1920).

Everything is generated here, on this machine, from code: no borrowed
footage, art, music, photos or characters. Visuals are procedural
(numpy gradients + nebula, PIL-drawn hooded traveller, portal, phoenix
of light, eclipse) and the soundtrack is synthesized sine pads and
plucks. Run: python3 make_video.py  ->  video.mp4 + audio.wav
Then build the judge sheet with the kit's exact ffmpeg commands.
"""

import math
import os
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 24
DUR = 60.0
N_FRAMES = int(DUR * FPS)
SCENE_LEN = DUR / 8.0
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_BIG = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

rng = np.random.default_rng(20261208)


# ---------------------------------------------------------------- sky
def sky_gradient(top, mid, bot):
    t = np.linspace(0, 1, H)[:, None, None]
    top = np.array(top, dtype=float)
    mid = np.array(mid, dtype=float)
    bot = np.array(bot, dtype=float)
    upper = top[None, None, :] * (1 - t) + mid[None, None, :] * t
    lower = mid[None, None, :] * (1 - t) + bot[None, None, :] * t
    w = np.clip((t - 0.45) / 0.2, 0, 1)
    w = w * w * (3 - 2 * w)
    arr = upper * (1 - w) + lower * w
    arr = np.repeat(arr, W, axis=1)
    return arr.astype(np.uint8)


def nebula(base, hues, seed):
    r = np.random.default_rng(seed)
    small = r.random((120, 68, 1)).astype(np.float32)
    img = Image.fromarray((small[:, :, 0] * 255).astype(np.uint8), "L")
    img = img.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(90))
    n = np.asarray(img, dtype=np.float32) / 255.0
    n = np.clip((n - 0.45) * 2.2, 0, 1)
    out = base.astype(np.float32).copy()
    for i, hue in enumerate(hues):
        c = np.array(hue, dtype=np.float32)
        wgt = n * (0.35 + 0.3 * math.sin(i * 2.1 + seed))
        out += wgt[:, :, None] * c[None, None, :]
    return np.clip(out, 0, 255).astype(np.uint8)


def stars(n, ymin=0, ymax=1500):
    xs = rng.integers(0, W, n)
    ys = rng.integers(ymin, ymax, n)
    rs = rng.uniform(1.0, 3.2, n)
    ph = rng.uniform(0, 2 * math.pi, n)
    sp = rng.uniform(0.4, 2.0, n)
    base = rng.uniform(120, 255, n)
    return list(zip(xs.tolist(), ys.tolist(), rs.tolist(),
                    ph.tolist(), sp.tolist(), base.tolist()))


def draw_stars(layer, star_list, t, color=(255, 255, 255)):
    d = ImageDraw.Draw(layer)
    for x, y, r, ph, sp, b in star_list:
        a = int(b * (0.55 + 0.45 * math.sin(t * sp + ph)))
        a = max(30, min(255, a))
        d.ellipse([x - r, y - r, x + r, y + r], fill=color + (a,))
        if r > 2.4:
            d.line([x - r * 3, y, x + r * 3, y], fill=color + (a // 3,), width=1)
            d.line([x, y - r * 3, x, y + r * 3], fill=color + (a // 3,), width=1)


def glow_disc(layer, cx, cy, r, color, peak=220):
    d = ImageDraw.Draw(layer)
    for rad, a in ((3.0, 30), (1.8, 70), (1.15, 140)):
        rr = r * rad
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=color + (a,))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (255,))


# ------------------------------------------------------- traveller sprite
def traveller_sprite(staff_up):
    s = Image.new("RGBA", (360, 820), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    # cloak
    d.polygon([(180, 90), (250, 200), (305, 800), (55, 800), (110, 200)],
              fill=(16, 10, 38, 255))
    d.polygon([(180, 90), (250, 200), (305, 800), (55, 800), (110, 200)],
              outline=(88, 60, 160, 255), width=3)
    # hood
    d.ellipse([110, 30, 250, 190], fill=(22, 14, 48, 255))
    d.ellipse([110, 30, 250, 190], outline=(96, 66, 170, 255), width=3)
    # face shadow with two faint star-eyes
    d.ellipse([140, 95, 220, 175], fill=(4, 2, 12, 255))
    d.ellipse([152, 128, 160, 136], fill=(180, 220, 255, 255))
    d.ellipse([200, 128, 208, 136], fill=(180, 220, 255, 255))
    # cloak fold lines
    for x0 in (140, 180, 220):
        d.line([x0, 230, x0 - 12, 780], fill=(52, 32, 96, 255), width=3)
    # staff
    if staff_up:
        d.line([292, 210, 322, 780], fill=(120, 90, 60, 255), width=9)
        ox, oy = 306, 168
    else:
        d.line([296, 300, 318, 790], fill=(120, 90, 60, 255), width=9)
        ox, oy = 306, 262
    for rr, a in ((48, 40), (30, 90), (17, 170)):
        d.ellipse([ox - rr, oy - rr, ox + rr, oy + rr], fill=(140, 220, 255, a))
    d.ellipse([ox - 18, oy - 18, ox + 18, oy + 18], fill=(220, 245, 255, 255))
    return s


TRAV_DOWN = traveller_sprite(False)
TRAV_UP = traveller_sprite(True)


def cliff(layer, y0=1560):
    d = ImageDraw.Draw(layer)
    d.polygon([(0, H), (0, y0 + 60), (180, y0), (420, y0 + 90), (700, y0 - 20),
               (900, y0 + 70), (W, y0), (W, H)], fill=(8, 5, 20, 255))
    for x in range(0, W, 90):
        d.line([x, y0 + 40 + (x % 170), x + 30, y0 + 130], fill=(30, 20, 60, 255), width=2)


def text_layer(text, font_path, size, y, color=(240, 235, 255), spacing=14):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(font_path, size)
    spaced = (" " * 0).join(list(text.replace(" ", "   ")))
    # letter-spacing by hand: draw char by char
    x = W // 2
    widths = [d.textlength(ch, font=f) + spacing for ch in text]
    total = sum(widths) - spacing
    x = (W - total) // 2
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=f, fill=color + (255,))
        x += w
    return img


def fade(img, a):
    if a <= 0:
        return Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if a >= 1:
        return img
    arr = np.asarray(img).copy()
    arr[:, :, 3] = (arr[:, :, 3].astype(float) * a).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


# ------------------------------------------------------------- scenes
SCENES = []


def scene_bg(top, mid, bot, hues, seed, nstars=420):
    base = sky_gradient(top, mid, bot)
    base = nebula(base, hues, seed)
    img = Image.fromarray(base, "RGB").convert("RGBA")
    return img, stars(nstars)


BG = {}
BG[0] = scene_bg((10, 6, 32), (46, 16, 88), (120, 40, 110),
                 [(150, 60, 180), (40, 120, 160)], 11)
BG[1] = scene_bg((8, 8, 40), (30, 20, 100), (90, 30, 130),
                 [(120, 60, 200), (30, 140, 170)], 22)
BG[2] = scene_bg((12, 6, 36), (52, 18, 96), (140, 60, 90),
                 [(170, 70, 160), (50, 110, 180)], 33)
BG[3] = scene_bg((10, 10, 44), (36, 26, 110), (110, 50, 140),
                 [(140, 80, 190), (40, 150, 150)], 44)
BG[4] = scene_bg((14, 8, 40), (48, 20, 92), (130, 55, 120),
                 [(160, 70, 170), (60, 120, 170)], 55)
BG[5] = scene_bg((8, 6, 34), (40, 16, 92), (110, 45, 130),
                 [(150, 60, 190), (35, 130, 165)], 66)
BG[6] = scene_bg((6, 4, 22), (26, 12, 60), (70, 26, 80),
                 [(110, 50, 150), (30, 90, 130)], 77)
BG[7] = scene_bg((20, 10, 50), (70, 30, 110), (220, 120, 110),
                 [(200, 110, 150), (90, 160, 180)], 88)

TITLE1 = text_layer("ASTRAL AGE", FONT_BIG, 110, 300)
SUB1 = text_layer("A ONE-MINUTE PILOT", FONT, 44, 470, color=(190, 200, 255))
TITLE8 = text_layer("ASTRAL AGE", FONT_BIG, 96, 260)
SUB8 = text_layer("EPISODE ONE - THE FIRST LIGHT", FONT, 40, 410,
                  color=(255, 220, 170))


def constellation(layer, t):
    pts = [(180, 320), (330, 240), (520, 300), (700, 210), (880, 300),
           (760, 430), (540, 470), (340, 430)]
    d = ImageDraw.Draw(layer)
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=(160, 220, 255, 200), width=3)
    for x, y in pts:
        r = 7 + 3 * math.sin(t * 2 + x)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(220, 245, 255, 255))


def portal(layer, t):
    cx, cy = W // 2, 800
    pulse = 1 + 0.05 * math.sin(t * 1.6)
    for rr, a in ((330, 60), (260, 110), (190, 170)):
        r = rr * pulse
        d = ImageDraw.Draw(layer)
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  outline=(150, 230, 255, a), width=10)
    glow_disc(layer, cx, cy, 60, (120, 200, 255), peak=120)
    d = ImageDraw.Draw(layer)
    for k in range(12):
        ang = t * 0.4 + k * math.pi / 6
        x = cx + 260 * pulse * math.cos(ang)
        y = cy + 260 * pulse * math.sin(ang)
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(220, 240, 255, 230))


def islands(layer, t):
    d = ImageDraw.Draw(layer)
    for i, (bx, by, s, hue) in enumerate([
            (180, 900, 150, (90, 60, 140)), (700, 700, 200, (70, 90, 160)),
            (420, 1150, 120, (110, 70, 150))]):
        dx = 30 * math.sin(t * 0.3 + i * 2.0)
        dy = 12 * math.sin(t * 0.5 + i)
        x, y = bx + dx, by + dy
        d.polygon([(x - s, y), (x + s, y), (x + s * 0.4, y + s * 0.7),
                   (x - s * 0.2, y + s * 0.9)], fill=hue + (255,))
        d.polygon([(x - s, y), (x + s, y), (x + s * 0.5, y - s * 0.35),
                   (x - s * 0.4, y - s * 0.3)], fill=(30, 160, 150, 255))
        glow_disc(layer, int(x), int(y - s * 0.45), 16, (140, 230, 255), peak=140)


def cupped_star(layer, t):
    cx, cy = W // 2, 900
    d = ImageDraw.Draw(layer)
    # cupped hands: two arcs
    d.arc([cx - 260, cy - 60, cx + 260, cy + 320], 200, 340,
          fill=(235, 190, 255, 255), width=34)
    d.arc([cx - 260, cy - 120, cx + 260, cy + 260], 200, 340,
          fill=(200, 150, 245, 255), width=26)
    pulse = 1 + 0.12 * math.sin(t * 2.2)
    glow_disc(layer, cx, cy, int(70 * pulse), (255, 230, 150), peak=180)
    for k in range(8):
        ang = t * 0.25 + k * math.pi / 4
        x = cx + 300 * math.cos(ang)
        y = cy + 300 * math.sin(ang) * 0.6
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(255, 230, 160, 220))


def rot_ellipse(layer, cx, cy, w, h, angle, fill):
    tmp = Image.new("RGBA", (int(w * 1.6), int(h * 1.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    d.ellipse([tmp.width // 2 - w // 2, tmp.height // 2 - h // 2,
               tmp.width // 2 + w // 2, tmp.height // 2 + h // 2], fill=fill)
    tmp = tmp.rotate(angle, resample=Image.BICUBIC, center=(tmp.width // 2, tmp.height // 2))
    layer.paste(tmp, (int(cx - tmp.width // 2), int(cy - tmp.height // 2)), tmp)


def phoenix(layer, t):
    cx = int(-300 + (t / SCENE_LEN) * (W + 600))
    cy = 620 + int(60 * math.sin(t * 0.8))
    d = ImageDraw.Draw(layer)
    # glow trail
    for k in range(8):
        x = cx - 140 - k * 80
        r = 55 - k * 6
        d.ellipse([x - r, cy - r // 2, x + r, cy + r // 2],
                  fill=(255, 150, 90, 55 - k * 5))
    # tail feathers
    rot_ellipse(layer, cx - 170, cy + 90, 260, 60, -28, (255, 130, 140, 220))
    rot_ellipse(layer, cx - 150, cy + 40, 220, 55, -12, (255, 170, 110, 220))
    # wings: broad curved sweeps
    rot_ellipse(layer, cx - 60, cy - 150, 380, 130, -38, (255, 170, 110, 235))
    rot_ellipse(layer, cx - 40, cy - 110, 300, 110, -30, (255, 200, 130, 235))
    rot_ellipse(layer, cx - 60, cy + 130, 340, 120, 32, (255, 120, 140, 235))
    rot_ellipse(layer, cx - 30, cy + 95, 260, 100, 24, (255, 160, 120, 235))
    # body + head + beak
    d.ellipse([cx - 90, cy - 42, cx + 110, cy + 42], fill=(255, 210, 140, 255))
    d.ellipse([cx + 85, cy - 48, cx + 155, cy + 18], fill=(255, 225, 160, 255))
    d.polygon([(cx + 150, cy - 30), (cx + 205, cy - 12), (cx + 148, cy - 2)],
              fill=(255, 180, 90, 255))
    d.ellipse([cx + 118, cy - 32, cx + 130, cy - 20], fill=(60, 20, 40, 255))
    glow_disc(layer, cx + 40, cy, 30, (255, 220, 150), peak=150)


def eclipse(layer, t):
    cx, cy = W // 2, 700
    d = ImageDraw.Draw(layer)
    for rr, a in ((330, 50), (280, 100), (235, 180)):
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  outline=(255, 190, 120, a), width=12)
    d.ellipse([cx - 210, cy - 210, cx + 210, cy + 210], fill=(4, 3, 10, 255))
    # staff beam pushing back
    beam = 120 + 60 * math.sin(t * 1.5)
    d.polygon([(cx - 40, 1500), (cx + 40, 1500), (cx + 14, cy + 200),
               (cx - 14, cy + 200)], fill=(150, 220, 255, int(beam)))


def shooting_star(layer, t, x0, y0, vx):
    x = x0 + vx * t
    y = y0 + 0.35 * vx * t
    if -100 < x < W + 100:
        d = ImageDraw.Draw(layer)
        for k in range(8):
            xx, yy = x - k * 22, y - k * 8
            d.ellipse([xx - 3, yy - 3, xx + 3, yy + 3],
                      fill=(255, 255, 255, 220 - k * 25))


def frame(i):
    t = i / FPS
    sc = min(7, int(t // SCENE_LEN))
    st = t - sc * SCENE_LEN
    bg, star_list = BG[sc]
    img = bg.copy()
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_stars(ov, star_list, t)
    bob = int(6 * math.sin(t * 1.8))
    tx, ty = (W - 360) // 2, 900 + bob
    if sc == 0:
        cliff(ov)
        img.paste(TRAV_DOWN, (tx, ty), TRAV_DOWN)
        img = Image.alpha_composite(img, ov)
        img = Image.alpha_composite(img, fade(TITLE1, min(1, st / 2.0)))
        img = Image.alpha_composite(img, fade(SUB1, min(1, max(0, (st - 1.0)) / 2.0)))
    elif sc == 1:
        constellation(ov, t)
        shooting_star(ov, st, 80, 500, 260)
        img.paste(TRAV_UP, (tx, ty), TRAV_UP)
        img = Image.alpha_composite(img, ov)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        glow_disc(glow, tx + 306, ty + 168, int(26 + 10 * math.sin(t * 3)),
                  (150, 225, 255), peak=170)
        img = Image.alpha_composite(img, glow)
    elif sc == 2:
        portal(ov, t)
        img.paste(TRAV_DOWN, (tx - 40, ty), TRAV_DOWN)
        img = Image.alpha_composite(img, ov)
    elif sc == 3:
        islands(ov, t)
        img.paste(TRAV_DOWN, (tx + int(40 * math.sin(t * 0.4)), ty), TRAV_DOWN)
        img = Image.alpha_composite(img, ov)
    elif sc == 4:
        cupped_star(ov, t)
        img = Image.alpha_composite(img, ov)
    elif sc == 5:
        phoenix(ov, st)
        shooting_star(ov, st, 1000, 300, -300)
        img.paste(TRAV_UP, (tx, ty), TRAV_UP)
        img = Image.alpha_composite(img, ov)
    elif sc == 6:
        eclipse(ov, t)
        img.paste(TRAV_UP, (tx, ty), TRAV_UP)
        img = Image.alpha_composite(img, ov)
    else:
        cliff(ov)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        glow_disc(glow, W // 2, 700, int(90 + 25 * math.sin(t * 1.2)),
                  (255, 200, 130), peak=110)
        img = Image.alpha_composite(img, glow)
        img.paste(TRAV_DOWN, (tx, ty), TRAV_DOWN)
        img = Image.alpha_composite(img, ov)
        img = Image.alpha_composite(img, fade(TITLE8, min(1, st / 2.0)))
        img = Image.alpha_composite(img, fade(SUB8, min(1, max(0, (st - 1.5)) / 2.0)))
    return img.convert("RGB")


# ---------------------------------------------------------------- audio
def make_audio(path):
    sr = 44100
    n = int(DUR * sr)
    t = np.arange(n) / sr
    # slow pad: Cmaj9-ish chord, gentle detune shimmer
    freqs = [130.81, 196.00, 246.94, 293.66, 329.63]
    pad = np.zeros(n)
    for k, f in enumerate(freqs):
        lfo = 0.75 + 0.25 * np.sin(2 * np.pi * (0.05 + 0.02 * k) * t)
        pad += lfo * np.sin(2 * np.pi * f * t)
        pad += 0.4 * lfo * np.sin(2 * np.pi * f * 2.005 * t)
    pad /= len(freqs)
    env = np.minimum(1, t / 4.0) * np.minimum(1, (DUR - t) / 4.0)
    pad *= env * 0.5
    # pentatonic plucks, one every 0.75 s
    scale = [523.25, 587.33, 659.25, 783.99, 880.00, 1046.50]
    pluck = np.zeros(n)
    prng = np.random.default_rng(7)
    for j, f in enumerate([scale[k] for k in prng.integers(0, len(scale), 80)]):
        s0 = int(j * 0.75 * sr)
        if s0 >= n:
            break
        ln = int(0.7 * sr)
        tt = np.arange(ln) / sr
        decay = np.exp(-tt * 6.0)
        pluck[s0:s0 + ln] += 0.35 * decay * np.sin(2 * np.pi * f * tt)
    # soft shimmer noise, very low
    shimmer = np.random.default_rng(3).normal(0, 0.02, n)
    shimmer = np.convolve(shimmer, np.ones(64) / 64, mode="same")
    mix = pad + pluck + shimmer * env
    mix = mix / np.max(np.abs(mix)) * 0.85
    stereo = np.stack([mix, mix * 0.94], axis=1)
    pcm = (stereo * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print("audio written:", path)


def main():
    make_audio(os.path.join(HERE, "audio.wav"))
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-i", os.path.join(HERE, "audio.wav"),
           "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "medium", "-crf", "22",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
           "-movflags", "+faststart",
           os.path.join(HERE, "video.mp4")]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(N_FRAMES):
        proc.stdin.write(frame(i).tobytes())
        if i % 240 == 0:
            print(f"frame {i}/{N_FRAMES}", flush=True)
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"ffmpeg failed: {proc.returncode}")
    print("video written:", os.path.join(HERE, "video.mp4"))


if __name__ == "__main__":
    main()
