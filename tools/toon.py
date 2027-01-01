"""Zaptaku TOON: video 100% desenho animado (sem cards/quadros), com a Zapi grande e narrada.
Uso: python3 tools/toon.py <config.json> <saida.mp4> <narracao.wav|-> [parte/total]
Cenario diferente por item (mar, floresta, por do sol, ceu rosa, deserto noturno, abismo, neve),
titulo em adesivo colorido, fala da Zapi em balao, confete e estrelinhas. Tudo gerado por codigo."""
import sys, os, json, math, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

CFG_PATH, OUT = sys.argv[1], sys.argv[2]
WAV = sys.argv[3] if len(sys.argv) > 3 else "-"
PART = sys.argv[4] if len(sys.argv) > 4 else "0/1"
sys.argv = [sys.argv[0], "x", CFG_PATH]          # mascot le argv[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mascot
mascot.NOBUBBLE = True; mascot.SW = 640; mascot.OS = 2.0; mascot.SS = 3
if WAV != "-" and os.path.exists(WAV): mascot.ENV = mascot.load_env(WAV)

W, H, FPS = 1080, 1920, 30
F = "/home/claude/reel/fonts/"
def dela(s): return ImageFont.truetype(F + "Dela.ttf", int(s))
def bang(s): return ImageFont.truetype(F + "Bangers.ttf", int(s))
INK = (24, 16, 40); CREAM = (255, 246, 229); YEL = (255, 210, 63); ORA = (255, 122, 26)
COL = {"CREAM": CREAM, "YEL": YEL, "ORA": ORA, "BLUE": (127, 214, 255), "PINK": (255, 143, 177), "GREEN": (182, 240, 106), "RED": (230, 57, 70)}
cfg = json.load(open(CFG_PATH)); NI = len(cfg["items"]); items = cfg["items"]
starts, TOTAL, N = mascot.starts, mascot.TOTAL, mascot.N

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def pop(x):                                 # overshoot 0 -> 1.15 -> 1
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    return 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2

# ---------------- cenarios ----------------
def grad(top, bot):
    a = np.linspace(0, 1, H)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - a) + np.array(bot)[None, None, :] * a)
    arr = np.repeat(arr, W, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")

def tile(draw_fn, h, fill_w=W):
    """camada que repete na horizontal, desenhada em 2x e reduzida"""
    im = Image.new("RGBA", (fill_w * 2, h * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    draw_fn(d, 2)
    return im.resize((fill_w, h), Image.LANCZOS)

def hills(color, amp, period, base, h=520, phase=0.0, outline=True):
    def fn(d, k):
        pts = [(x * k, (base + amp * math.sin(x / W * period * 2 * math.pi + phase) + amp * .4 * math.sin(x / W * period * 4 * math.pi + phase * 2)) * k) for x in range(0, W + 1, 6)]
        pts += [(W * k, h * k), (0, h * k)]
        d.polygon(pts, fill=color)
        if outline: d.line(pts[:-2], fill=INK, width=5 * k)
    return tile(fn, h)

def trees(color, trunk, base, h=520):
    rnd = random.Random(5)
    def fn(d, k):
        d.rectangle((0, (base + 10) * k, W * k, h * k), fill=color)
        for i in range(9):
            x = (i + .5) * W / 9 + rnd.randint(-20, 20); s = rnd.randint(70, 110)
            d.rectangle(((x - 9) * k, (base - 10) * k, (x + 9) * k, (base + 24) * k), fill=trunk)
            for j in range(3):
                y = base - 10 - j * s * .42
                d.polygon([((x - s * (.55 - j * .12)) * k, y * k), ((x + s * (.55 - j * .12)) * k, y * k), (x * k, (y - s * .7) * k)], fill=color, outline=INK)
    return tile(fn, h)

def clouds(color, ys, h=420):
    rnd = random.Random(11)
    def fn(d, k):
        for i, y in enumerate(ys):
            x = (i + .3) * W / len(ys) + rnd.randint(-30, 30)
            for dx, dy, r in [(0, 0, 60), (55, 14, 48), (-55, 16, 44), (20, -30, 48)]:
                for ox in (0, -W, W):
                    d.ellipse(((x + dx + ox - r) * k, (y + dy - r) * k, (x + dx + ox + r) * k, (y + dy + r) * k), fill=color)
    return tile(fn, h)

def waves(c1, c2, base, h=520):
    def fn(d, k):
        d.rectangle((0, (base + 30) * k, W * k, h * k), fill=c2)
        for x in range(-60, W + 80, 90):
            d.pieslice(((x) * k, (base) * k, (x + 100) * k, (base + 90) * k), 180, 360, fill=c1, outline=INK, width=4 * k)
    return tile(fn, h)

WORLDS = [
    dict(name="burst", top=(86, 46, 190), bot=(255, 120, 90), burst=True),
    dict(name="sea", top=(96, 190, 255), bot=(210, 245, 255), sun=((840, 300), (255, 225, 90)), clouds=(255, 255, 255), waves=((60, 170, 220), (30, 120, 200))),
    dict(name="forest", top=(140, 220, 150), bot=(235, 250, 200), sun=((250, 320), (255, 245, 150)), clouds=(255, 255, 255), trees=((40, 140, 90), (110, 70, 40)), hills=((100, 190, 110), 40, 1.0, 1160)),
    dict(name="sunset", top=(255, 150, 100), bot=(255, 225, 160), sun=((540, 1010), (255, 110, 60)), clouds=(255, 200, 190), hills=((150, 70, 160), 50, 1.0, 1130), hills2=((110, 50, 140), 30, 2.0, 1200)),
    dict(name="pink", top=(255, 130, 190), bot=(255, 225, 245), sun=((820, 330), (255, 245, 200)), clouds=(255, 255, 255), hills=((255, 170, 210), 45, 1.0, 1150), hearts=True),
    dict(name="night", top=(25, 20, 90), bot=(150, 70, 150), moon=((800, 300), (255, 245, 200)), stars=True, hills=((230, 160, 70), 55, 1.0, 1140), hills2=((200, 120, 60), 35, 2.0, 1210)),
    dict(name="abyss", top=(6, 8, 36), bot=(45, 25, 95), hills=((30, 60, 90), 60, 1.0, 1120), hills2=((20, 40, 70), 40, 2.0, 1200), glow=True),
    dict(name="snow", top=(25, 70, 120), bot=(150, 215, 240), aurora=True, stars=True, hills=((235, 245, 255), 70, 1.0, 1110), hills2=((190, 220, 240), 40, 2.0, 1200), snow=True),
]
for w in WORLDS:
    w["sky"] = grad(w["top"], w["bot"])
    if "clouds" in w: w["cl"] = clouds(w["clouds"], [330, 470, 610, 250])
    if "waves" in w: w["wv"] = waves(w["waves"][0], w["waves"][1], 40)
    if "trees" in w: w["tr"] = trees(w["trees"][0], w["trees"][1], 150)
    if "hills" in w: c, a, p, b = w["hills"]; w["h1"] = hills(c, a, p, b - 1000 + 60, 620)
    if "hills2" in w: c, a, p, b = w["hills2"]; w["h2"] = hills(c, a, p, b - 1000 + 60, 620, phase=1.3)
rnd = random.Random(3)
STARS = [(rnd.randint(0, W), rnd.randint(40, 1000), rnd.random() * 6.28, rnd.choice([3, 4, 5])) for _ in range(70)]
CONF = [(rnd.random(), rnd.random(), rnd.random() * 6.28, rnd.choice([YEL, ORA, CREAM, COL["PINK"], COL["BLUE"], COL["GREEN"]]), rnd.uniform(.5, 1.2)) for _ in range(46)]

def scroll_paste(base, layer, y, speed, T):
    off = int((T * speed) % W)
    base.alpha_composite(layer, (-off, y)); base.alpha_composite(layer, (W - off, y))

def star_shape(d, cx, cy, r, fill, rot=0.0, n=5, inner=0.5, outline=INK, w=5):
    pts = []
    for i in range(n * 2):
        a = rot + i * math.pi / n - math.pi / 2; rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)
    if outline: d.line(pts + [pts[0]], fill=outline, width=w)

def draw_bg(T, world, t):
    w = WORLDS[world]
    im = w["sky"].copy(); d = ImageDraw.Draw(im)
    if w.get("burst"):
        for i in range(18):
            a0 = T * 0.25 + i * 2 * math.pi / 18; a1 = a0 + math.pi / 18
            d.polygon([(540, 900), (540 + 2200 * math.cos(a0), 900 + 2200 * math.sin(a0)), (540 + 2200 * math.cos(a1), 900 + 2200 * math.sin(a1))], fill=(255, 150, 110) if i % 2 else (140, 90, 230))
        d.ellipse((340, 700, 740, 1100), fill=(255, 220, 90))
    if "sun" in w:
        (sx, sy), sc = w["sun"]; r = 120 + 6 * math.sin(T * 2)
        d.ellipse((sx - r - 18, sy - r - 18, sx + r + 18, sy + r + 18), fill=tuple(min(255, c + 20) for c in sc))
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=sc, outline=INK, width=6)
    if "moon" in w:
        (sx, sy), sc = w["moon"]
        d.ellipse((sx - 100, sy - 100, sx + 100, sy + 100), fill=sc, outline=INK, width=6)
        d.ellipse((sx - 40, sy - 90, sx + 90, sy + 40), fill=(245, 230, 185))
    if w.get("stars"):
        for x, y, ph, r in STARS:
            a = 0.5 + 0.5 * math.sin(T * 3 + ph)
            if a > 0.25: star_shape(d, x, y, r * (1 + a), CREAM, T, 4, 0.4, None)
    if w.get("aurora"):
        for i, c in enumerate([(90, 255, 190), (120, 200, 255), (200, 140, 255)]):
            pts = [(x, 330 + i * 70 + 50 * math.sin(x / 170 + T * 0.9 + i)) for x in range(0, W + 1, 20)]
            d.line(pts, fill=c, width=46, joint="curve")
    if "cl" in w: scroll_paste(im, w["cl"], 100, 18, T)
    if "h2" in w: scroll_paste(im, w["h2"], 940, 10, T)
    if "h1" in w: scroll_paste(im, w["h1"], 940, 26, T)
    if "tr" in w: scroll_paste(im, w["tr"], 1000, 40, T)
    if "wv" in w:
        scroll_paste(im, w["wv"], 1090, 60, T)
        scroll_paste(im, w["wv"], 1170, -40, T)
    d = ImageDraw.Draw(im)
    if w.get("glow"):
        for i in range(26):
            x = (i * 97 + 30 * math.sin(T + i)) % W; y = (1900 - ((T * 90 + i * 83) % 1700)); r = 6 + (i % 4) * 3
            d.ellipse((x - r * 2, y - r * 2, x + r * 2, y + r * 2), fill=(90, 70, 160)); d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 255, 230))
    if w.get("snow"):
        for i in range(60):
            x = (i * 131 + 40 * math.sin(T * 1.3 + i)) % W; y = (T * 140 + i * 67) % 1920; r = 4 + (i % 3) * 2
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255))
    if w.get("hearts"):
        for i in range(10):
            x = (i * 113 + 30 * math.sin(T + i)) % W; y = 1500 - ((T * 70 + i * 160) % 1300)
            d.ellipse((x - 16, y - 16, x, y), fill=(255, 90, 150)); d.ellipse((x, y - 16, x + 16, y), fill=(255, 90, 150)); d.polygon([(x - 16, y - 6), (x + 16, y - 6), (x, y + 22)], fill=(255, 90, 150))
    return im

# ---------------- texto estilo desenho ----------------
def wrap(text, font, maxw, d):
    words = text.split(); lines = []; cur = ""
    for wd in words:
        t2 = (cur + " " + wd).strip()
        if d.textlength(t2, font=font) <= maxw or not cur: cur = t2
        else: lines.append(cur); cur = wd
    lines.append(cur); return lines

def sticker(text, size, fill, ang=0.0, scale=1.0, maxw=960, font=dela, stroke=14, shadow=(24, 16, 40), sh_col=None):
    tmp = Image.new("RGBA", (10, 10)); td = ImageDraw.Draw(tmp)
    f = font(size); lines = wrap(text, f, maxw, td)
    while max(td.textlength(l, font=f) for l in lines) > maxw and size > 30: size -= 6; f = font(size); lines = wrap(text, f, maxw, td)
    lh = int(size * 1.12); wpx = int(max(td.textlength(l, font=f) for l in lines)) + stroke * 4; hpx = lh * len(lines) + stroke * 4 + 16
    im = Image.new("RGBA", (wpx, hpx), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = wpx / 2; y = stroke * 2 + i * lh + lh / 2
        d.text((x + 0, y + 10), l, font=f, fill=sh_col or shadow, anchor="mm", stroke_width=stroke, stroke_fill=sh_col or shadow)
        d.text((x, y), l, font=f, fill=fill, anchor="mm", stroke_width=stroke, stroke_fill=INK)
    if scale != 1.0: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if ang: im = im.rotate(ang, expand=True, resample=Image.BICUBIC)
    return im

def put(base, im, cx, cy): base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def bubble(base, text, cx, top, k, tail_to, fill=CREAM, shown=1.0):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1))); f = bang(68)
    lines = wrap(text, f, 720, d0); lh = 78
    bw = int(max(d0.textlength(l, font=f) for l in lines)) + 90; bh = lh * len(lines) + 60
    im = Image.new("RGBA", (bw + 40, bh + 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x0, y0 = 20, 10
    d.rounded_rectangle((x0 + 8, y0 + 10, x0 + bw + 8, y0 + bh + 10), 46, fill=INK)
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), 46, fill=fill, outline=INK, width=8)
    tx = x0 + bw * 0.5 + (tail_to - cx) * 0.25
    d.polygon([(tx - 34, y0 + bh - 4), (tx + 34, y0 + bh - 4), (tx + (tail_to - cx) * 0.15, y0 + bh + 96)], fill=fill)
    d.line([(tx - 34, y0 + bh - 2), (tx + (tail_to - cx) * 0.15, y0 + bh + 96), (tx + 34, y0 + bh - 2)], fill=INK, width=8)
    d.rectangle((tx - 30, y0 + bh - 8, tx + 30, y0 + bh + 2), fill=fill)
    # texto revelado palavra por palavra
    allw = sum(len(l.split()) for l in lines); n = int(allw * shown + 0.999); c = 0
    for i, l in enumerate(lines):
        ws = l.split(); vis = " ".join(ws[:max(0, min(len(ws), n - c))]); c += len(ws)
        if vis: d.text((x0 + bw / 2, y0 + 30 + i * lh + lh / 2), l if len(vis.split()) == len(ws) else vis, font=f, fill=INK, anchor="mm") if len(vis.split()) == len(ws) else d.text((x0 + 45, y0 + 30 + i * lh + lh / 2), vis, font=f, fill=INK, anchor="lm")
    if k != 1.0: im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    base.alpha_composite(im, (int(cx - im.width / 2), int(top)))

def confetti(base, T, t0, strength=1.0):
    d = ImageDraw.Draw(base); tt = T - t0
    if tt < 0: return
    for x, y, ph, c, s in CONF:
        px = x * W + math.sin(tt * 2 + ph) * 40; py = ((y * 1400 + tt * 420 * s) % 1500) - 100
        if tt < 0.6: py = 900 - (900 - py) * ease(tt / 0.6) if False else py
        d.rectangle((px - 9, py - 5, px + 9, py + 5), fill=c, outline=INK, width=2)

def render(T):
    fi = int(round(T * FPS))
    si = max(k for k in range(len(starts)) if starts[k] <= T + 1e-9); t = T - starts[si]
    last = si == NI; cta = si == NI + 1; hook = si == 0
    world = 0 if (hook or cta) else si
    bg = draw_bg(T, world, t)
    # zoom-punch no inicio de cada cena
    if t < 0.25:
        z = 1 + 0.05 * (1 - t / 0.25); bg = bg.resize((int(W * z), int(H * z)), Image.BILINEAR).crop((int((W * z - W) / 2), int((H * z - H) / 2), int((W * z - W) / 2) + W, int((H * z - H) / 2) + H))
    # confete
    if last or cta: confetti(bg, T, starts[si] + 0.2)
    # conteudo
    if hook:
        y = 150
        for i, ln in enumerate(cfg["hook_lines"]):
            txt, col, sz = ln[0], COL.get(ln[1], CREAM), ln[2]
            k = pop((T - 0.1 - i * 0.16) / 0.35)
            base_im = sticker(txt, int(sz * 0.9), col, stroke=16, maxw=960)
            if k > 0:
                im = sticker(txt, int(sz * 0.9), col, ang=(-3 if i % 2 else 3) + math.sin(T * 2 + i) * 1.5, scale=k, stroke=16)
                put(bg, im, 540, y + base_im.height / 2)
            y += base_im.height - 34
        k = pop((T - 0.9) / 0.4)
        if k > 0: put(bg, sticker(cfg["hook_box"], 70, ORA, ang=-4 + math.sin(T * 3) * 1.5, scale=k, font=bang, stroke=12, maxw=900), 540, y + 60)
    elif cta:
        k = pop((t - 0.05) / 0.4)
        for i, ln in enumerate(cfg["cta_title"]):
            kk = pop((t - 0.05 - i * 0.15) / 0.4)
            if kk > 0: put(bg, sticker(ln, 100, YEL if i else CREAM, ang=math.sin(T * 2 + i) * 2, scale=kk, stroke=15), 540, 260 + i * 190)
        cols = [COL["BLUE"], ORA, COL["GREEN"]]
        for i, (txt, _c) in enumerate(cfg["cta_boxes"]):
            kk = pop((t - 0.9 - i * 0.35) / 0.4)
            if kk > 0: put(bg, sticker(txt, 66, cols[i % 3], ang=(-3, 3, -2)[i % 3] + math.sin(T * 3 + i) * 1.5, scale=kk, font=bang, stroke=12, maxw=880), 540, 690 + i * 150)
    else:
        it = items[si - 1]; col = COL[it["col"]] if isinstance(it["col"], str) else it["col"]
        # selo numerado
        kb = pop((t - 0.05) / 0.4)
        if kb > 0:
            st = Image.new("RGBA", (420, 420), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
            star_shape(sd, 210, 210, 190, col, T * 0.6, 12, 0.72, INK, 8)
            sd.text((210, 215), f"{si}/{NI}", font=dela(104), fill=CREAM, anchor="mm", stroke_width=9, stroke_fill=INK)
            st = st.resize((int(420 * kb * 0.62), int(420 * kb * 0.62)), Image.LANCZOS); put(bg, st.rotate(math.sin(T * 2) * 6, resample=Image.BICUBIC), 190, 200)
        # titulo
        kt = pop((t - 0.12) / 0.4)
        t_im = sticker(it["title"], 124, CREAM, maxw=900, stroke=16)
        ty = 400; by = ty + t_im.height / 2 + 30
        if kt > 0: put(bg, sticker(it["title"], 124, CREAM, ang=-2 + math.sin(T * 2.2) * 1.6, scale=kt, maxw=900, stroke=16), 560, ty)
        kg = pop((t - 0.45) / 0.35)
        if kg > 0: put(bg, sticker(it["badge"], 66, col, ang=3, scale=kg, font=bang, stroke=11, maxw=820), 540, by)
        sy = by + 85
        d = ImageDraw.Draw(bg)
        for s_ in range(5):
            ks = pop((t - 0.7 - s_ * 0.12) / 0.3)
            if ks > 0:
                filled = s_ < it["rating"]
                star_shape(d, 330 + s_ * 105, sy + 8 * math.sin(T * 4 + s_), 44 * ks, YEL if filled else (90, 80, 120), math.sin(T * 1.5 + s_) * .2, 5, 0.5, INK, 6)
        kb2 = pop((t - 0.9) / 0.35)
        if kb2 > 0 and t < 7.4:
            shown = min(1.0, max(0.0, (t - 1.0) / 3.6)); fade = 1.0 if t < 6.9 else max(0.0, 1 - (t - 6.9) / 0.5)
            bubble(bg, it["why"], 540, max(sy + 60, 800), kb2 * (0.92 + 0.08 * fade), 560, YEL if last else CREAM, shown)
    # Zapi
    z = mascot.draw_frame(T)
    bg.alpha_composite(z, (540 - 600, 1920 - z.height + 150))
    if last or cta:
        d = ImageDraw.Draw(bg)
        for i in range(8):
            ph = T * 2.3 + i; sx = 120 + i * 120 + math.sin(ph) * 16; sy = 1250 + (i % 3) * 70 + math.cos(ph * 1.3) * 14
            star_shape(d, sx, sy, 14 + 8 * math.sin(ph * 2), YEL if i % 2 else CREAM, ph, 4, 0.4, None)
    # marca
    bg.alpha_composite(sticker("@zaptaku", 44, CREAM, stroke=8, maxw=420), (W - 400, 20))
    # flash de transicao
    if t < 0.16 and si > 0:
        fl = Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - t / 0.16)))); bg.alpha_composite(fl)
    # fade final
    if T > TOTAL - 0.4: bg.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (T - (TOTAL - 0.4)) / 0.4))))
    return bg.convert("RGB")

if __name__ == "__main__":
    if OUT.endswith(".png"):
        render(float(PART)).save(OUT); sys.exit()
    part, parts = map(int, PART.split("/"))
    a = N * part // parts; b = N * (part + 1) // parts
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(a, b): p.stdin.write(render(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
