"""Zapi v2 - mascote original do Zaptaku (garota otaku) animada por codigo, com lip-sync.
Uso:
  python3 tools/mascot.py <base.mp4> <config.json> <saida.mp4> [narracao.wav]
  python3 tools/mascot.py x <config.json> preview.png <segundos>      (so um quadro)
Se narracao.wav existir, a boca acompanha o volume da voz e o audio e mixado no video.
Personagem 100% original."""
import sys, json, math, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
SS = 2
SW, SH = 1080, 480
Y0 = H - SH
BPM = 76; BAR = 60 / BPM * 4
F = "/home/claude/reel/fonts/"

INK = (24, 16, 40); CREAM = (255, 246, 229); YEL = (255, 210, 63); ORA = (255, 122, 26)
HAIR = (128, 82, 222); HAIR_L = (170, 128, 255); HAIR_D = (88, 52, 170)
SKIN = (255, 225, 205); SKIN_D = (245, 190, 170); BLUSH = (255, 140, 160)
HOOD = (255, 128, 30); HOOD_L = (255, 165, 70); HOOD_D = (210, 90, 10)

cfg = json.load(open(sys.argv[2]))
NI = len(cfg["items"])
durs = [BAR] + [3 * BAR] * (NI - 1) + [2 * BAR] + [1.5 * BAR]
starts = []; a = 0
for d in durs: starts.append(a); a += d
TOTAL = a; N = int(round(TOTAL * FPS))
LINES = cfg.get("mascot_lines") or ["Bora começar!", "Esse é a base!", "Clássico, ó!", "Esse vicia!", "Boa escolha!", "Quase lá...", "Esse é pesado!", "O MELHOR! ZAP!"]
CTA_LINE = cfg.get("mascot_cta") or "Comenta aí!"
ENV = None   # envelope de voz por quadro (0..1)

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def spring(t, k=9.0, z=4.5):   # 1 -> 0 com oscilacao amortecida
    return math.exp(-z * t) * math.cos(k * t) if t >= 0 else 0

def spline(pts, closed=True, n=10):
    P = list(pts); out = []
    m = len(P)
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p0 = P[(i - 1) % m] if closed or i > 0 else P[0]
        p1 = P[i]; p2 = P[(i + 1) % m]
        p3 = P[(i + 2) % m] if closed or i + 2 < m else P[-1]
        for s in range(n):
            t = s / n; t2 = t * t; t3 = t2 * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in (0, 1)))
    if not closed: out.append(P[-1])
    return out

def draw_frame(T):
    fi = int(round(T * FPS))
    si = max(k for k in range(len(starts)) if starts[k] <= T + 1e-9)
    t = T - starts[si]
    hook = si == 0; last = si == NI; cta = si == NI + 1
    happy = last or cta
    img = Image.new("RGBA", (SW * SS, SH * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # ---- voz / boca ----
    e = float(ENV[min(fi, len(ENV) - 1)]) if ENV is not None else ((0.5 + 0.5 * math.sin(T * 22)) if (t < 2.6) else 0)
    talk = e > 0.06
    mouth = min(1.0, e * 1.6)

    # ---- movimento principal (antecipacao / squash & stretch) ----
    rise = 1 - ease((T - 0.15) / 0.55)
    idle = math.sin(T * 2 * math.pi * 0.9) * 4
    beat = t if si >= 1 else T            # tempo desde o inicio da cena
    hop = 0.0
    if si >= 1:
        if beat < 0.12: hop = beat / 0.12 * 10             # agacha (antecipacao)
        elif beat < 0.55: hop = -math.sin((beat - 0.12) / 0.43 * math.pi) * 46   # pula
        else: hop = spring(beat - 0.55, 14, 7) * 7          # aterrissa com mola
    if last and beat < 1.6: hop += -abs(math.sin(beat * 6.5)) * 22 * (1 - beat / 1.6)
    squash = 1.0
    if si >= 1 and beat < 0.12: squash = 1 - beat / 0.12 * 0.06
    elif si >= 1 and 0.55 <= beat < 0.9: squash = 1 + spring(beat - 0.55, 14, 7) * -0.05
    breath = math.sin(T * 2.4) * 2.5
    oy = 34 + rise * 440 + idle + hop
    cx = 300 + (math.sin(T * 0.7) * 6) + (spring(beat - 0.12, 10, 5) * 8 if si >= 1 else 0)
    roll = math.sin(T * 1.6) * 3 + (7 * math.sin(T * 4) if cta else 0) + (4 * math.sin(T * 14) * e if talk else 0)

    def X(v): return P_(cx + v)
    def Y(v): return P_(v * 1.0 + oy)
    def P_(v): return int(v * SS)
    def pt(px, py, sh=0.0):   # ponto da cabeca com roll e cisalhamento
        dx = roll * (1 - py / 330) * 1.3
        return (X(px + dx + sh), Y(py))
    def poly(pts, fill, outline=INK, w=5, sh=0.0, smooth=False, closed=True):
        q = spline(pts, closed) if smooth else pts
        pp = [pt(x, y, sh) for x, y in q]
        d.polygon(pp, fill=fill)
        if outline: d.line(pp + [pp[0]] if closed else pp, fill=outline, width=P_(w), joint="curve")
    def circ(x, y, r, fill, outline=INK, w=5):
        d.ellipse((X(x - r), Y(y - r), X(x + r), Y(y + r)), fill=fill, outline=outline, width=P_(w if outline else 0))

    # ---- movimento secundario do cabelo (atraso) ----
    lag = spring(beat, 8, 3.2) * (14 if si >= 1 else 6) + math.sin(T * 3.1) * 7
    lag2 = spring(beat - 0.08, 8, 3.2) * 16 + math.sin(T * 3.1 - 0.7) * 9

    # ===== rabos de cavalo (atras) =====
    for s in (-1, 1):
        sw = lag * s * 0.6 + math.sin(T * 3.1 + s) * 6
        pts = [(s * 100, 128), (s * 158, 150), (s * (196 + sw * .5), 230), (s * (206 + sw), 330), (s * (186 + sw * 1.4), 415),
               (s * (165 + sw * 1.2), 455), (s * (150 + sw * 1.0), 385), (s * (140 + sw * .6), 300), (s * 118, 205)]
        poly(pts, HAIR_D, smooth=True)
        st = [(s * 140, 160), (s * (170 + sw * .5), 240), (s * (178 + sw), 330), (s * (168 + sw * 1.3), 400)]
        d.line([pt(x, y) for x, y in spline(st, False)], fill=HAIR, width=P_(16), joint="curve")
        d.line([pt(x + s * 6, y) for x, y in spline(st, False)], fill=HAIR_L, width=P_(5), joint="curve")

    # ===== capuz (atras do pescoco) e corpo =====
    bw = 1 + (1 - squash) * 0.6
    body = [(-215, 500), (-210, 420), (-178, 352), (-104, 318), (0, 312), (104, 318), (178, 352), (210, 420), (215, 500)]
    bp = [(X(x * bw), Y(y + breath * (1 if y < 400 else 0))) for x, y in spline(body, True, 8)]
    # capuz
    hood = [(-125, 330), (-140, 290), (-95, 262), (0, 256), (95, 262), (140, 290), (125, 330)]
    d.polygon([(X(x), Y(y)) for x, y in spline(hood, True, 8)], fill=HOOD_D, outline=INK)
    d.line([(X(x), Y(y)) for x, y in spline(hood, True, 8)], fill=INK, width=P_(5))
    d.polygon(bp, fill=HOOD)
    # sombra lateral
    shade = [(110, 330), (205, 380), (214, 500), (120, 500), (150, 400)]
    d.polygon([(X(x * bw), Y(y)) for x, y in shade], fill=HOOD_D)
    # dobras
    for (x1, y1, x2, y2) in [(-120, 430, -70, 500), (-150, 400, -125, 440), (70, 440, 110, 500)]:
        d.line((X(x1), Y(y1), X(x2), Y(y2)), fill=HOOD_D, width=P_(6))
    d.line(bp + [bp[0]], fill=INK, width=P_(6), joint="curve")
    # pescoco
    d.rectangle((X(-30), Y(296), X(30), Y(352)), fill=SKIN)
    d.polygon([(X(-30), Y(296)), (X(30), Y(296)), (X(30), Y(332)), (X(0), Y(344)), (X(-30), Y(332))], fill=SKIN_D)
    # gola em V + cordoes
    d.polygon([(X(-62), Y(322)), (X(62), Y(322)), (X(0), Y(400))], fill=HOOD_D, outline=INK)
    d.polygon([(X(-30), Y(312)), (X(30), Y(312)), (X(0), Y(352))], fill=SKIN)
    for s in (-1, 1):
        cs = math.sin(T * 2.4 + s) * 2
        d.line((X(s * 26), Y(352), X(s * (32 + cs)), Y(452)), fill=CREAM, width=P_(7))
        circ(s * (32 + cs), 456, 7, YEL, INK, 3)
    bolt = [(-20, 408), (14, 408), (0, 440), (28, 440), (-32, 496), (-12, 456), (-36, 456)]
    d.polygon([(X(x * 0.9), Y(y)) for x, y in bolt], fill=YEL, outline=INK)

    # ===== bracos =====
    def hand(x, y, wave=0.0, point=False, fist=False):
        circ(x, y, 30, SKIN, INK, 5)
        if point:
            d.line((X(x + 4), Y(y - 10), X(x + 10), Y(y - 66)), fill=INK, width=P_(22)); d.line((X(x + 4), Y(y - 10), X(x + 10), Y(y - 64)), fill=SKIN, width=P_(14))
        elif not fist:
            for k in (-1, 0, 1):
                ang = k * 0.32 + wave * 0.25
                x2 = x + math.sin(ang) * 52; y2 = y - math.cos(ang) * 52
                d.line((X(x), Y(y - 10), X(x2), Y(y2)), fill=INK, width=P_(17)); d.line((X(x), Y(y - 10), X(x2), Y(y2)), fill=SKIN, width=P_(10))
            circ(x - 26, y + 2, 11, SKIN, INK, 4)
    def arm(s, shoulder, elbow, handp, **kw):
        pts = [shoulder, elbow, handp]
        d.line([(X(x), Y(y)) for x, y in pts], fill=INK, width=P_(64), joint="curve")
        d.line([(X(x), Y(y)) for x, y in pts], fill=HOOD, width=P_(52), joint="curve")
        d.line([(X(x), Y(y)) for x, y in pts], fill=HOOD_L if s < 0 else HOOD, width=P_(14), joint="curve")
        # punho da manga
        circ(handp[0], handp[1], 35, HOOD_D, INK, 5)
        hand(handp[0], handp[1] - 4, **kw)
    # braco esquerdo: gesto por cena
    if happy or (si >= 1 and beat < 0.9):
        arm(-1, (-170, 372), (-215, 290), (-222 - 8 * math.sin(T * 8), 200 + 8 * math.cos(T * 8)), fist=True)
    else:
        arm(-1, (-172, 380), (-205, 440), (-180, 500), fist=True)
    # braco direito: aponta para o card durante o item, acena no CTA/ultimo
    if cta or last:
        w = math.sin(T * 9)
        arm(1, (170, 372), (215 + 6 * w, 292), (228 + 30 * w, 196 + 6 * abs(w)), wave=w)
    elif si >= 1 and beat < 5.0:
        pu = ease(beat / 0.35)
        arm(1, (172, 378), (205, 440 - 90 * pu), (215, 500 - 250 * pu), point=True)
    else:
        arm(1, (172, 380), (205, 440), (180, 500), fist=True)

    # ===== cabelo de tras da cabeca =====
    back = [(-140, 190), (-128, 120), (-80, 68), (0, 48), (80, 68), (128, 120), (140, 190), (132, 250), (90, 292), (0, 300), (-90, 292), (-132, 250)]
    poly(back, HAIR_D, smooth=True, sh=lag2 * 0.15)

    # ===== rosto (queixo pontudo de anime) =====
    half = [(0, 92), (66, 104), (108, 148), (120, 208), (108, 262), (76, 302), (34, 324), (0, 330)]
    face = half + [(-x, y) for x, y in reversed(half[1:-1])]
    poly(face, SKIN, smooth=True)
    # sombra da franja e do queixo
    poly([(-112, 168), (-60, 190), (0, 198), (60, 190), (112, 168), (112, 148), (66, 104), (0, 92), (-66, 104), (-108, 148)], SKIN_D, outline=None, smooth=True)
    d.arc((pt(-86, 0)[0], Y(262), pt(86, 0)[0], Y(340)), 20, 160, fill=SKIN_D, width=P_(10))
    # orelhas escondidas pelos fones; bochechas
    for s in (-1, 1):
        d.ellipse((pt(s * 78 - 26, 0)[0], Y(262), pt(s * 78 + 26, 0)[0], Y(290)), fill=BLUSH)
        for k in (-1, 0, 1):
            d.line((pt(s * 78 + k * 12 - 8, 0)[0], Y(266), pt(s * 78 + k * 12 + 2, 0)[0], Y(286)), fill=(255, 100, 130), width=P_(3))

    # ===== olhos =====
    blink = (T % 3.7) < 0.12 or ((T + 1.9) % 5.3) < 0.1
    look_x = 6 * math.sin(T * 0.8) + (10 * ease(1 - beat / 0.8) if si >= 1 else 0)
    look_y = -5 * ease(1 - beat / 0.8) if si >= 1 else 0
    for s in (-1, 1):
        ex, ey = s * 53, 226
        if happy and (math.sin(T * 5) > -0.3):
            d.arc((pt(ex - 34, 0)[0], Y(ey - 26), pt(ex + 34, 0)[0], Y(ey + 34)), 195, 345, fill=INK, width=P_(10))
            d.line((pt(ex + s * 30, 0)[0], Y(ey - 8), pt(ex + s * 42, 0)[0], Y(ey - 20)), fill=INK, width=P_(6))
        elif blink:
            d.arc((pt(ex - 34, 0)[0], Y(ey - 22), pt(ex + 34, 0)[0], Y(ey + 26)), 10, 170, fill=INK, width=P_(9))
        else:
            ew, eh = 37, 50
            d.ellipse((pt(ex - ew, 0)[0], Y(ey - eh), pt(ex + ew, 0)[0], Y(ey + eh)), fill=(255, 255, 255), outline=INK, width=P_(4))
            ix, iy = ex + look_x * 0.5, ey + 4 + look_y * 0.5
            iw, ih = 30, 44
            d.ellipse((pt(ix - iw, 0)[0], Y(iy - ih), pt(ix + iw, 0)[0], Y(iy + ih)), fill=(70, 40, 160))
            for k, col in enumerate([(110, 70, 215), (160, 110, 245), (215, 165, 255)]):   # gradiente da iris
                shrink = 4 + k * 5
                d.ellipse((pt(ix - iw + shrink, 0)[0], Y(iy - ih + 20 + k * 9), pt(ix + iw - shrink, 0)[0], Y(iy + ih - 3)), fill=col)
            d.ellipse((pt(ix - 14, 0)[0], Y(iy - 22), pt(ix + 14, 0)[0], Y(iy + 16)), fill=INK)
            d.ellipse((pt(ix - 22, 0)[0], Y(iy - 36), pt(ix - 2, 0)[0], Y(iy - 14)), fill=(255, 255, 255))
            d.ellipse((pt(ix + 8, 0)[0], Y(iy + 10), pt(ix + 20, 0)[0], Y(iy + 24)), fill=(255, 255, 255))
            d.arc((pt(ex - ew - 2, 0)[0], Y(ey - eh - 3), pt(ex + ew + 2, 0)[0], Y(ey + eh - 10)), 192, 348, fill=INK, width=P_(9))
            d.line((pt(ex + s * (ew + 1), 0)[0], Y(ey - 22), pt(ex + s * (ew + 15), 0)[0], Y(ey - 36)), fill=INK, width=P_(6))
        # sobrancelha (sobe quando fala / animada)
        by = 168 - (9 if talk else 0) - (10 if happy else 0) + (4 if blink else 0)
        d.arc((pt(ex - 32, 0)[0], Y(by - 4), pt(ex + 32, 0)[0], Y(by + 22)), 200, 335, fill=HAIR_D, width=P_(7))
    # nariz + boca
    d.line((pt(0, 0)[0], Y(262), pt(3, 0)[0], Y(268)), fill=SKIN_D, width=P_(5))
    mh = 6 + 34 * (mouth if not happy else max(mouth, 0.55))
    if mh > 10:
        mw = 22 + 8 * mouth
        d.ellipse((pt(-mw, 0)[0], Y(282), pt(mw, 0)[0], Y(282 + mh)), fill=(150, 40, 70), outline=INK, width=P_(4))
        d.ellipse((pt(-mw * .55, 0)[0], Y(282 + mh * .5), pt(mw * .55, 0)[0], Y(282 + mh - 2)), fill=(255, 130, 150))
        d.rectangle((pt(-mw * .7, 0)[0], Y(284), pt(mw * .7, 0)[0], Y(284 + min(10, mh * .3))), fill=(255, 255, 255))
    else:
        d.arc((pt(-18, 0)[0], Y(276), pt(18, 0)[0], Y(300)), 20, 160, fill=INK, width=P_(5))

    # ===== franja + mechas laterais =====
    sh = lag * 0.4
    bang = [(-128, 196), (-122, 128), (-86, 78), (0, 58), (86, 78), (122, 128), (128, 196), (104, 160), (92, 214), (60, 156), (40, 204), (12, 146), (0, 200), (-18, 148), (-44, 206), (-64, 154), (-92, 214), (-106, 160)]
    up = spline([bang[0], bang[1], bang[2], bang[3], bang[4], bang[5], bang[6]], False, 8)
    poly(up + bang[7:], HAIR, smooth=False, sh=sh)
    for (cx1, cy1, cx2, cy2) in [(-70, 86, -40, 150), (-10, 70, 6, 140), (56, 84, 40, 150)]:   # brilho do cabelo
        d.line([pt(x, y, sh) for x, y in spline([(cx1, cy1), ((cx1 + cx2) / 2 - 10, (cy1 + cy2) / 2), (cx2, cy2)], False)], fill=HAIR_L, width=P_(8), joint="curve")
    for s in (-1, 1):
        poly([(s * 112, 160), (s * 134, 240), (s * (132 + lag * s * .3), 330), (s * (118 + lag * s * .3), 362), (s * 108, 300), (s * 100, 220)], HAIR, smooth=True, sh=0)

    # ===== ahoge (antena) com raio =====
    wig = math.sin(T * 6) * 5 * (1 + e * 2) + lag * 0.5
    ah = [(0, 70), (-6 + wig * .3, 40), (10 + wig * .7, 14), (-2 + wig, -14)]
    sp = spline(ah, False)
    d.line([pt(x, y) for x, y in sp], fill=INK, width=P_(13), joint="curve")
    d.line([pt(x, y) for x, y in sp], fill=HAIR, width=P_(7), joint="curve")
    tipx, tipy = -2 + wig, -14
    d.polygon([pt(tipx - 12, tipy - 2), pt(tipx + 10, tipy - 2), pt(tipx + 2, tipy - 18), pt(tipx + 16, tipy - 18), pt(tipx - 14, tipy - 46), pt(tipx - 4, tipy - 22), pt(tipx - 16, tipy - 22)], fill=YEL, outline=INK)

    # ===== fones de ouvido =====
    band = spline([(-128, 190), (-124, 110), (-72, 58), (0, 42), (72, 58), (124, 110), (128, 190)], False, 10)
    d.line([pt(x, y) for x, y in band], fill=INK, width=P_(18), joint="curve")
    d.line([pt(x, y) for x, y in band], fill=YEL, width=P_(9), joint="curve")
    for s in (-1, 1):
        x0 = pt(s * 132, 0)[0]
        d.rounded_rectangle((x0 - P_(30), Y(170), x0 + P_(30), Y(262)), P_(22), fill=ORA, outline=INK, width=P_(6))
        d.rounded_rectangle((x0 - P_(16), Y(186), x0 + P_(16), Y(246)), P_(12), fill=HOOD_L, outline=None)
        pulse = 1 + 0.25 * e
        d.ellipse((x0 - P_(8 * pulse), Y(216 - 8 * pulse), x0 + P_(8 * pulse), Y(216 + 8 * pulse)), fill=YEL)

    img = img.resize((SW, SH), Image.LANCZOS)
    d2 = ImageDraw.Draw(img)

    # ===== balao de fala / onomatopeia =====
    line = None; bt = 0
    if hook and T > 0.9: line = LINES[0]; bt = T - 0.9
    elif cta and t > 0.3: line = CTA_LINE; bt = t - 0.3
    elif 1 <= si <= NI and 0.35 < t < 5.4: line = LINES[min(si, len(LINES) - 1)]; bt = t - 0.35
    if line:
        k = min(1.0, bt / 0.22) * (1 + 0.12 * math.sin(min(1, bt / 0.35) * math.pi))
        if si <= NI and t > 4.9: k *= max(0.0, 1 - (t - 4.9) / 0.5)
        if k > 0.02:
            f = ImageFont.truetype(F + "Bangers.ttf", max(8, int(62 * k)))
            tw = d2.textlength(line, font=f); bw2 = tw + 70; bh = 110 * k
            bx0 = 540; by0 = 150 - bh / 2
            fillc = YEL if last else CREAM
            d2.rounded_rectangle((bx0 + 5, by0 + 7, bx0 + bw2 + 5, by0 + bh + 7), 34, fill=INK)
            d2.rounded_rectangle((bx0, by0, bx0 + bw2, by0 + bh), 34, fill=fillc, outline=INK, width=6)
            d2.polygon([(bx0 + 2, by0 + bh - 38 * k), (bx0 - 84 * k, by0 + bh + 42 * k), (bx0 + 58 * k, by0 + bh - 2)], fill=fillc, outline=INK)
            d2.text((bx0 + 35, by0 + bh / 2 - 4), line, font=f, fill=INK, anchor="lm")
    # linhas de impacto no pulo + faiscas
    if si >= 1 and 0.12 < beat < 0.5:
        for i in range(5):
            xx = 90 + i * 110; a0 = (beat - 0.12) / 0.38
            d2.line((xx, SH - 20, xx + (i - 2) * 6, SH - 20 - 50 * a0), fill=CREAM, width=5)
    if happy:
        for i in range(8):
            ph = T * 2.3 + i * 0.95
            sx = 40 + i * 70 + math.sin(ph) * 14; sy = 60 + (i % 3) * 55 + math.cos(ph * 1.3) * 12
            r = 8 + 5 * math.sin(ph * 2)
            d2.polygon([(sx, sy - r * 1.7), (sx + r * .5, sy - r * .5), (sx + r * 1.7, sy), (sx + r * .5, sy + r * .5), (sx, sy + r * 1.7), (sx - r * .5, sy + r * .5), (sx - r * 1.7, sy), (sx - r * .5, sy - r * .5)], fill=YEL if i % 2 else CREAM)
    return img


def load_env(wav):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", wav, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    spf = 16000 // FPS
    n = len(x) // spf
    r = np.sqrt((x[:n * spf].reshape(n, spf) ** 2).mean(axis=1))
    r = r / (np.percentile(r, 95) + 1e-9)
    r = np.clip(r, 0, 1)
    # suaviza (abre/fecha natural)
    k = np.array([0.25, 0.5, 0.25]); r = np.convolve(r, k, mode="same")
    r[r < 0.08] = 0
    return r


if __name__ == "__main__":
    base, _, out = sys.argv[1], sys.argv[2], sys.argv[3]
    wav = sys.argv[4] if len(sys.argv) > 4 else None
    if base == "x":
        draw_frame(float(sys.argv[4])).save(out); sys.exit()
    if wav and os.path.exists(wav): ENV = load_env(wav)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", base,
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{SW}x{SH}", "-r", str(FPS), "-i", "-"]
    if wav and os.path.exists(wav):
        cmd += ["-i", wav, "-filter_complex",
                f"[0:v][1:v]overlay=0:{Y0}:shortest=1[v];[0:a]volume=0.55[m];[2:a]volume=1.6,apad[n];[m][n]amix=inputs=2:duration=first:normalize=0[a]",
                "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-filter_complex", f"[0:v][1:v]overlay=0:{Y0}:shortest=1[v]", "-map", "[v]", "-map", "0:a", "-c:a", "copy"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(N):
        p.stdin.write(draw_frame(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
