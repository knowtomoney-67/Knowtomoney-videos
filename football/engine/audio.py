import os
import sys, json, wave
import numpy as np
import subprocess

name = sys.argv[1]
extra = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 and sys.argv[2] else []  # thump times
out = os.path.expanduser(f"~/kv/out/{name}")
tm = json.load(open(f"{out}/timing.json"))
SR = 44100
dur = tm["total"] + 0.6
n = int(SR * dur)
t = np.arange(n) / SR
rng = np.random.default_rng(1)


def note(f):
    return 440 * 2 ** ((f - 69) / 12)


def env(length, a=0.005, r=0.2):
    k = np.arange(length) / SR
    return np.minimum(1, k / a) * np.exp(-k / r)


mus = np.zeros(n)
bpm = 118
beat = 60 / bpm
chords = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]  # Am F C G
step = beat / 2
k = 0
pos = 0.0
while pos < dur:
    bar = int(pos / (beat * 4)) % 4
    ch = chords[bar]
    i0 = int(pos * SR)
    L = int(SR * step * 0.95)
    if i0 + int(SR * beat) >= n:
        break
    tt = np.arange(L) / SR
    # arp pluck
    f = note(ch[k % 3] + 12 * (1 if (k // 3) % 2 else 0))
    w = (np.sign(np.sin(2 * np.pi * f * tt)) * 0.3 + np.sin(2 * np.pi * f * tt) * 0.7) * env(L, 0.003, 0.09)
    mus[i0:i0 + L] += w * 0.10
    # bass every beat
    if k % 2 == 0:
        fb = note(ch[0] - 24)
        Lb = int(SR * beat * 0.9)
        tb = np.arange(Lb) / SR
        b = np.sin(2 * np.pi * fb * tb) + 0.3 * np.sin(4 * np.pi * fb * tb)
        mus[i0:i0 + Lb] += b * env(Lb, 0.01, 0.35) * 0.20
    # kick on beats, hat offbeats
    if k % 2 == 0:
        Lk = int(SR * 0.18); tk = np.arange(Lk) / SR
        kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-tk * 30)) * tk) * np.exp(-tk * 18)
        mus[i0:i0 + Lk] += kick * 0.28
    else:
        Lh = int(SR * 0.05)
        mus[i0:i0 + Lh] += rng.normal(0, 1, Lh) * np.exp(-np.arange(Lh) / SR * 80) * 0.04
    pos += step
    k += 1
# pad drone
for c in range(4):
    pass
fade = np.minimum(1, t / 1.0) * np.minimum(1, (dur - t) / 1.2)
mus *= fade

sfx = np.zeros(n)
def add(at, sig):
    i = int(at * SR)
    if 0 <= i < n:
        m = min(len(sig), n - i)
        sfx[i:i + m] += sig[:m]

Lp = int(SR * 0.09); tp = np.arange(Lp) / SR
pop = np.sin(2 * np.pi * (500 + 900 * tp / tp[-1]) * tp) * np.exp(-tp * 40) * 0.22
for ln in tm["lines"]:
    add(ln["start"] - 0.04, pop)
Lt = int(SR * 0.4); tt_ = np.arange(Lt) / SR
thump = (np.sin(2 * np.pi * (60 + 80 * np.exp(-tt_ * 20)) * tt_) * np.exp(-tt_ * 9) + rng.normal(0, 1, Lt) * np.exp(-tt_ * 25) * 0.4) * 0.5
for x in extra:
    add(x, thump)

# voice
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}/voice_raw.wav", "-ar", str(SR), "-ac", "1",
                "-af", "highpass=f=80,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,volume=1.6", f"{out}/voice44.wav"], check=True)
with wave.open(f"{out}/voice44.wav") as w:
    v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
vv = np.zeros(n); vv[:min(n, len(v))] = v[:n]
# duck music under voice
envv = np.convolve(np.abs(vv), np.ones(4410) / 4410, mode="same")
duck = 1 - 0.45 * np.clip(envv * 12, 0, 1)
mix = vv * 1.0 + mus * duck * 0.9 + sfx
mix = mix / max(1.0, np.max(np.abs(mix)) / 0.95)
st = np.stack([mix, mix], 1)
with wave.open(f"{out}/mix.wav", "w") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print("mix ok", dur)
