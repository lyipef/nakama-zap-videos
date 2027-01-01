"""Mascote original do Zaptaku ("Zapi"): garota otaku animada por codigo.
Uso: python3 tools/mascot.py base.mp4 config.json saida.mp4
Desenha a personagem em faixa inferior (y 1440-1920) e reage a cada cena
(gancho, itens 1-7, CTA) com os mesmos tempos do gen.py. Personagem 100% original."""
import sys, json, math, subprocess
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
SS = 2                      # supersampling
SW, SH = 1080, 480          # faixa da personagem
Y0 = H - SH
BPM = 76; BAR = 60 / BPM * 4
F = "/home/claude/reel/fonts/"
def bang(s): return ImageFont.truetype(F + "Bangers.ttf", int(s * SS))

INK = (17, 17, 17); CREAM = (255, 246, 229); YEL = (255, 210, 63); ORA = (255, 122, 26)
HAIR = (132, 84, 214); HAIR_D = (96, 56, 170); SKIN = (255, 224, 200); BLUSH = (255, 150, 160)
EYE = (120, 70, 220); HOOD = (255, 122, 26); HOOD_D = (214, 92, 10)

cfg = json.load(open(sys.argv[2]))
NI = len(cfg["items"])
durs = [BAR] + [3 * BAR] * (NI - 1) + [2 * BAR] + [1.5 * BAR]
starts = []; a = 0
for d in durs: starts.append(a); a += d
TOTAL = a; N = int(round(TOTAL * FPS))

LINES = cfg.get("mascot_lines") or ["Bora começar!", "Esse é a base!", "Clássico, ó!", "Esse vicia!", "Boa escolha!", "Quase lá...", "Esse é pesado!", "O MELHOR! ZAP!"]
CTA_LINE = cfg.get("mascot_cta") or "Comenta aí!"

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(x):
    x = max(0, min(1, x))
    return 1 + 0.18 * math.sin(x * math.pi) * (1 - x) * 3 if x < 1 else 1

def P(v): return int(v * SS)

def draw_frame(T):
    si = max(k for k in range(len(starts)) if starts[k] <= T + 1e-9)
    t = T - starts[si]
    last = (si == NI)            # ultimo item
    cta = (si == NI + 1)
    hook = (si == 0)
    img = Image.new("RGBA", (SW * SS, SH * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # entrada: sobe de baixo no gancho
    rise = 1 - ease((T - 0.2) / 0.6)
    bob = math.sin(T * 2 * math.pi * 1.1) * 5
    jump = 0
    if si >= 1 and t < 0.5: jump = -math.sin(t / 0.5 * math.pi) * 34   # pulinho a cada item novo
    if last and t < 1.2: jump = -abs(math.sin(t * 7)) * 26 * (1 - t / 1.2)
    cx = 300; oy = rise * 420 + bob + jump
    tilt = math.sin(T * 1.7) * 6 + (10 if cta else 0) * math.sin(T * 5)
    talking = (t < 2.6) and not (hook and T < 0.8)
    mouth_open = (0.5 + 0.5 * math.sin(T * 22)) if talking else 0
    blink = (T % 3.4) < 0.13
    happy = last or cta

    def X(v): return P(cx + v)
    def Y(v): return P(v + oy)

    # rabos de cavalo (atras)
    sw = math.sin(T * 3.2) * 16
    for s in (-1, 1):
        pts = [(s * 105, 130), (s * (175 + sw * s * 0.5), 200), (s * (215 + sw * s), 310), (s * (170 + sw * s), 390), (s * 120, 250)]
        d.polygon([(X(px), Y(py)) for px, py in pts], fill=HAIR_D, outline=INK)
        d.line([(X(px), Y(py)) for px, py in pts + [pts[0]]], fill=INK, width=P(5))
    # corpo: moletom laranja
    body = [(-190, 480), (-165, 345), (-95, 300), (95, 300), (165, 345), (190, 480)]
    d.polygon([(X(px), Y(py)) for px, py in body], fill=HOOD)
    d.line([(X(px), Y(py)) for px, py in body], fill=INK, width=P(6))
    d.polygon([(X(-70), Y(300)), (X(70), Y(300)), (X(0), Y(372))], fill=HOOD_D, outline=INK)
    for s in (-1, 1):   # cordoes
        d.line([(X(s * 22), Y(345)), (X(s * 26), Y(420))], fill=CREAM, width=P(7))
    # raio amarelo no peito
    bolt = [(-18, 385), (12, 385), (-2, 415), (24, 415), (-30, 470), (-12, 430), (-34, 430)]
    d.polygon([(X(px), Y(py)) for px, py in bolt], fill=YEL, outline=INK)
    # bracos
    def arm(s, raised, wave=0):
        if raised:
            hx, hy = s * (205 + wave * 22), 190 + abs(wave) * 10
            pts = [(s * 165, 360), (s * 190, 300), (hx, hy + 55)]
        else:
            hx, hy = s * 185, 440
            pts = [(s * 160, 350), (s * 195, 400), (hx, hy)]
        d.line([(X(px), Y(py)) for px, py in pts], fill=HOOD, width=P(52), joint="curve")
        d.line([(X(px), Y(py)) for px, py in pts], fill=INK, width=P(6), joint="curve")
        r = 28
        d.ellipse((X(hx - r), Y(hy - r), X(hx + r), Y(hy + r)), fill=SKIN, outline=INK, width=P(6))
    arm(-1, happy or (si >= 1 and t < 1.0), 0)
    arm(1, cta or last, math.sin(T * 9) if (cta or last) else 0)

    # cabeca (com tilt simples: desloca topo)
    tx = tilt
    def HX(v, hy): return X(v + tx * (1 - hy / 330))
    # cabelo de tras
    d.ellipse((HX(-150, 120), Y(45), HX(150, 120), Y(330)), fill=HAIR, outline=INK, width=P(6))
    # rosto
    d.ellipse((HX(-118, 160), Y(85), HX(118, 160), Y(320)), fill=SKIN, outline=INK, width=P(6))
    # franja
    bang_pts = [(-125, 170), (-100, 90), (-40, 60), (40, 60), (100, 90), (125, 170), (95, 140), (60, 185), (30, 130), (-5, 190), (-40, 135), (-75, 180), (-95, 140)]
    d.polygon([(HX(px, py), Y(py)) for px, py in bang_pts], fill=HAIR, outline=INK)
    d.line([(HX(px, py), Y(py)) for px, py in bang_pts + [bang_pts[0]]], fill=INK, width=P(5))
    # grampo raio
    cl = [(55, 78), (85, 78), (72, 104), (96, 104), (52, 152), (66, 112), (46, 112)]
    d.polygon([(HX(px, py), Y(py)) for px, py in cl], fill=YEL, outline=INK)
    # olhos
    for s in (-1, 1):
        ex, ey = s * 52, 215
        if blink:
            d.line((HX(ex - 30, ey), Y(ey), HX(ex + 30, ey), Y(ey)), fill=INK, width=P(7))
        elif happy and math.sin(T * 6) > -0.2:      # olhos de estrela/^^
            d.arc((HX(ex - 30, ey), Y(ey - 22), HX(ex + 30, ey), Y(ey + 30)), 200, 340, fill=INK, width=P(8))
        else:
            d.ellipse((HX(ex - 31, ey), Y(ey - 42), HX(ex + 31, ey), Y(ey + 40)), fill=(255, 255, 255), outline=INK, width=P(5))
            d.ellipse((HX(ex - 21, ey), Y(ey - 30), HX(ex + 21, ey), Y(ey + 34)), fill=EYE)
            d.ellipse((HX(ex - 11, ey), Y(ey - 14), HX(ex + 11, ey), Y(ey + 16)), fill=INK)
            d.ellipse((HX(ex - 16, ey), Y(ey - 24), HX(ex - 2, ey), Y(ey - 8)), fill=(255, 255, 255))
        d.ellipse((HX(s * 80 - 22, 255), Y(245), HX(s * 80 + 22, 255), Y(268)), fill=BLUSH)
    # boca
    if mouth_open > 0.15 or happy:
        h = 8 + 22 * max(mouth_open, 0.6 if happy else 0)
        d.ellipse((HX(-20, 265), Y(272), HX(20, 265), Y(272 + h)), fill=(150, 40, 60), outline=INK, width=P(4))
    else:
        d.arc((HX(-16, 265), Y(262), HX(16, 265), Y(288)), 20, 160, fill=INK, width=P(5))
    # fones de ouvido
    d.arc((HX(-135, 120), Y(45), HX(135, 120), Y(300)), 200, 340, fill=INK, width=P(16))
    d.arc((HX(-135, 120), Y(45), HX(135, 120), Y(300)), 200, 340, fill=YEL, width=P(8))
    for s in (-1, 1):
        d.rounded_rectangle((HX(s * 128 - 24, 210), Y(182), HX(s * 128 + 24, 210), Y(268)), P(16), fill=ORA, outline=INK, width=P(6))

    img = img.resize((SW, SH), Image.LANCZOS)
    d2 = ImageDraw.Draw(img)

    # balao de fala
    line = None; bt = 0
    if hook and T > 1.0: line = LINES[0]; bt = T - 1.0
    elif cta and t > 0.3: line = CTA_LINE; bt = t - 0.3
    elif 1 <= si <= NI and t > 0.35 and t < 5.2: line = LINES[min(si, len(LINES) - 1)]; bt = t - 0.35
    if line:
        k = pop(bt / 0.35) * ease(bt / 0.2)
        if si <= NI and t > 4.7: k *= max(0, 1 - (t - 4.7) / 0.5)
        f = ImageFont.truetype(F + "Bangers.ttf", int(62 * k) or 1)
        tw = d2.textlength(line, font=f); bw = tw + 70; bh = 110 * k
        bx0 = 520; by0 = 105 - bh / 2 + 55
        d2.rounded_rectangle((bx0 + 5, by0 + 7, bx0 + bw + 5, by0 + bh + 7), 34, fill=INK)
        d2.rounded_rectangle((bx0, by0, bx0 + bw, by0 + bh), 34, fill=CREAM if not last else YEL, outline=INK, width=6)
        d2.polygon([(bx0 + 2, by0 + bh - 35 * k), (bx0 - 70 * k, by0 + bh + 38 * k), (bx0 + 55 * k, by0 + bh - 2)], fill=CREAM if not last else YEL, outline=INK)
        d2.text((bx0 + 35, by0 + bh / 2 - 6), line, font=f, fill=INK, anchor="lm")
    # faiscas no ultimo item / CTA
    if last or cta:
        for i in range(6):
            ph = T * 2.2 + i * 1.05
            sx = 60 + i * 95 + math.sin(ph) * 14; sy = 70 + (i % 3) * 55 + math.cos(ph * 1.3) * 12
            r = 9 + 5 * math.sin(ph * 2)
            d2.polygon([(sx, sy - r * 1.6), (sx + r * .5, sy - r * .5), (sx + r * 1.6, sy), (sx + r * .5, sy + r * .5), (sx, sy + r * 1.6), (sx - r * .5, sy + r * .5), (sx - r * 1.6, sy), (sx - r * .5, sy - r * .5)], fill=YEL if i % 2 else CREAM)
    return img

if __name__ == "__main__":
    base, _, out = sys.argv[1], sys.argv[2], sys.argv[3]
    if len(sys.argv) > 4:   # modo preview: png de um instante
        draw_frame(float(sys.argv[4])).save(out); sys.exit()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", base,
           "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{SW}x{SH}", "-r", str(FPS), "-i", "-",
           "-filter_complex", f"[0:v][1:v]overlay=0:{Y0}:shortest=1[v]", "-map", "[v]", "-map", "0:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(N):
        p.stdin.write(draw_frame(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
