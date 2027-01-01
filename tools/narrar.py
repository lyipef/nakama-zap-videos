"""Monta a trilha de narracao (wav) a partir de clipes sceneK.mp3 (K=0 gancho, 1..N itens, N+1 CTA).
Uso: python3 tools/narrar.py <config.json> <pasta_clipes> <saida.wav>
Cada fala comeca no inicio da cena (ou logo apos a anterior, se a anterior passou do tempo). Cena sem clipe fica muda."""
import sys, json, os, subprocess
BAR = 60 / 76 * 4
cfg = json.load(open(sys.argv[1])); NI = len(cfg["items"]); folder = sys.argv[2]; out = sys.argv[3]
durs = [BAR] + [3 * BAR] * (NI - 1) + [2 * BAR] + [1.5 * BAR]
starts = [sum(durs[:i]) for i in range(len(durs))]; TOTAL = sum(durs)
inputs = []; filt = []; prev_end = 0.0; placed = []
for k in range(len(durs)):
    f = os.path.join(folder, f"scene{k}.mp3")
    if not os.path.exists(f): continue
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
    st = max(starts[k] + (0.15 if k == 0 else 0.3), prev_end + 0.12)
    tempo = 1.0
    if st + dur > TOTAL - 0.2: tempo = min(1.25, dur / (TOTAL - 0.2 - st))
    inputs += ["-i", f]; i = len(placed)
    filt.append(f"[{i}:a]atempo={tempo:.3f},adelay={int(st*1000)}|{int(st*1000)}[a{i}]")
    placed.append(i); prev_end = st + dur / tempo
    print(f"cena {k}: {st:.2f}s -> {prev_end:.2f}s (slot {starts[k]:.1f}-{starts[k]+durs[k]:.1f})")
mix = "".join(f"[a{i}]" for i in placed) + f"amix=inputs={len(placed)}:normalize=0,apad=whole_dur={TOTAL:.2f}[o]"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + inputs + ["-filter_complex", ";".join(filt + [mix]), "-map", "[o]", "-ar", "44100", "-ac", "1", out], check=True)
