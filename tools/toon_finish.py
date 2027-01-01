"""Fecha o video TOON: junta as 2 partes, cria musica+SFX e mistura com a narracao.
Uso: python3 tools/toon_finish.py <config.json> <pasta_partes> <narracao.wav> <saida.mp4>
A pasta de partes deve ter part0.mp4 e part1.mp4 (geradas por tools/toon.py ... 0/2 e 1/2)."""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx
cfgp, parts, nar, out = sys.argv[1:5]
cfg = json.load(open(cfgp)); NI = len(cfg["items"])
BAR = 60 / 76 * 4
durs = [BAR] + [3 * BAR] * (NI - 1) + [2 * BAR] + [1.5 * BAR]; st = [sum(durs[:i]) for i in range(len(durs))]; TOTAL = sum(durs)
ev = [(0.05, fx.impact(0.5))]
for k in range(1, NI + 1):
    ev += [(st[k], fx.whoosh(0.4, 0.3)), (st[k] + 0.2, fx.blip(1400, 0.07, 0.2)), (st[k] + 0.9, fx.chime(880 if k < NI else 1320, 0.15))]
ev += [(st[NI + 1], fx.impact(0.6)), (st[NI + 1], fx.chime(990, 0.3))]
mus = os.path.join(parts, "musica_sfx.wav"); fx.mix_sfx(cfg["wav"], mus, ev, music_gain=0.55)
lst = os.path.join(parts, "list.txt"); open(lst, "w").write("file 'part0.mp4'\nfile 'part1.mp4'\n")
mudo = os.path.join(parts, "video_mudo.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", mudo], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mudo, "-i", mus, "-i", nar, "-filter_complex",
    f"[1:a]volume=0.5,afade=t=in:st=0:d=0.4,afade=t=out:st={TOTAL-1.8:.2f}:d=1.7[m];[2:a]volume=1.7[n];[m][n]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
print("ok", out)
