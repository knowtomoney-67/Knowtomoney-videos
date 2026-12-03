"""Mix Thorsten lines (v{i}.wav from ../pipeline/tts.py) + calm synth beat + pops -> mix.wav (run in work dir)."""
import json, wave, sys
import numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import ktm
SR = 44100
n = int(SR * ktm.DUR)
rng = np.random.default_rng(2)
def env(L, a, r):
    k = np.arange(L) / SR
    return np.minimum(1, k / a) * np.exp(-k / r)
def note(m):
    return 440 * 2 ** ((m - 69) / 12)
mus = np.zeros(n)
beat = 60 / 100
chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
pos, k = 0.0, 0
while pos + beat < ktm.DUR:
    ch = chords[int(pos / (beat * 4)) % 4]
    i0 = int(pos * SR); L = int(SR * beat / 2 * 0.95); tt = np.arange(L) / SR
    f = note(ch[k % 3] + 12)
    mus[i0:i0 + L] += np.sin(2 * np.pi * f * tt) * env(L, 0.004, 0.12) * 0.07
    if k % 2 == 0:
        Lb = int(SR * beat * 0.9); tb = np.arange(Lb) / SR
        mus[i0:i0 + Lb] += np.sin(2 * np.pi * note(ch[0] - 24) * tb) * env(Lb, 0.01, 0.4) * 0.16
        Lk = int(SR * 0.16); tk = np.arange(Lk) / SR
        mus[i0:i0 + Lk] += np.sin(2 * np.pi * (50 + 80 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 18) * 0.22
    else:
        Lh = int(SR * 0.04)
        mus[i0:i0 + Lh] += rng.normal(0, 1, Lh) * np.exp(-np.arange(Lh) / SR * 90) * 0.03
    pos += beat / 2; k += 1
t = np.arange(n) / SR
mus *= np.minimum(1, t / 1.0) * np.minimum(1, (ktm.DUR - t) / 1.2)
voice = np.zeros(n); sfx = np.zeros(n)
Lp = int(SR * 0.09); tp = np.arange(Lp) / SR
pop = np.sin(2 * np.pi * (500 + 900 * tp / tp[-1]) * tp) * np.exp(-tp * 40) * 0.18
Lt = int(SR * 0.4); tq = np.arange(Lt) / SR
thump = (np.sin(2 * np.pi * (60 + 80 * np.exp(-tq * 20)) * tq) * np.exp(-tq * 9)) * 0.45
def add(buf, sig, at):
    i = int(at * SR)
    if 0 <= i < n:
        m = min(len(sig), n - i); buf[i:i + m] += sig[:m]
for i, l in enumerate(ktm.LINES):
    with wave.open(f"v{i}.wav") as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    add(voice, a * 1.5, l["start"])
    add(sfx, pop, l["start"] - 0.05)
    if l.get("stamp"):
        add(sfx, thump, l["start"] + 0.25)
add(sfx, thump * 0.8, ktm.VEND + 0.5)
envv = np.convolve(np.abs(voice), np.ones(4410) / 4410, mode="same")
mix = voice + mus * (1 - 0.5 * np.clip(envv * 12, 0, 1)) + sfx
mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
with wave.open("mix.wav", "w") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())
print("mix ok", round(ktm.DUR, 2))
