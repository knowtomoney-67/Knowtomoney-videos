"""Usage: python3 tts.py NAME script.json [length_scale]
script.json = [["scene", "Sentence."], ...]  -> ~/kv/out/NAME/voice_raw.wav + timing.json"""
import json, subprocess, sys, wave, os
import numpy as np

name = sys.argv[1]
lines = [(x["scene"], x["t"]) if isinstance(x, dict) else tuple(x) for x in json.load(open(sys.argv[2]))]
ls = float(sys.argv[3]) if len(sys.argv) > 3 else 0.95
out = f"/home/claude/kv/out/{name}"
voice = "/home/claude/voices/en_US-ryan-high.onnx"
os.makedirs(out, exist_ok=True)
SR = 22050
GAP = 0.18
pcm, timing = [], []
t = 0.35
pcm.append(np.zeros(int(SR * t), np.int16))
for k, (scene, text) in enumerate(lines):
    f = f"{out}/l{k:02d}.wav"
    subprocess.run(["python3", "-m", "piper", "-m", voice, "--length-scale", str(ls), "--sentence-silence", "0", "-f", f],
                   input=text.encode(), check=True, capture_output=True)
    with wave.open(f) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    nz = np.nonzero(np.abs(a) > 300)[0]
    a = a[max(0, nz[0] - 400): nz[-1] + 800]
    d = len(a) / SR
    timing.append({"scene": scene, "text": text, "start": t, "end": t + d})
    pcm.append(a)
    gap = GAP + (0.15 if k + 1 < len(lines) and lines[k + 1][0] != scene else 0)
    pcm.append(np.zeros(int(SR * gap), np.int16))
    t += d + gap
pcm.append(np.zeros(int(SR * 1.2), np.int16))
allp = np.concatenate(pcm)
with wave.open(f"{out}/voice_raw.wav", "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(allp.tobytes())
total = len(allp) / SR
json.dump({"lines": timing, "total": total}, open(f"{out}/timing.json", "w"), indent=1)
print(name, "voice end", round(timing[-1]["end"], 2), "total", round(total, 2), "(voice end must be >= 61)")
