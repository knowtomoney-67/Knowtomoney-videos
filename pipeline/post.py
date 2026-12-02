import json, wave, subprocess, glob, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

FPS, SR, W, H = 30, 44100, 1080, 1920
F_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
F_MED = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
S = json.load(open("script.json")); TM = json.load(open("timing.json")); SH = json.load(open("shots.json"))
shots, END = SH["shots"], SH["end"]
COLS = {"y": (250, 204, 21), "r": (239, 68, 68), "g": (34, 197, 94)}

# ---------------- audio ----------------
n = int(END * SR)
def load(p):
    with wave.open(p) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
def add(buf, sig, at, g=1.0):
    i = int(at * SR); j = min(len(buf), i + len(sig))
    if i < len(buf): buf[i:j] += sig[: j - i] * g
voice = np.zeros(n)
for i, l in enumerate(TM["lines"]):
    add(voice, load(f"v{i}.wav"), l["start"] + (0.12 if i == 0 else 0))
voice *= 0.95 / (np.abs(voice).max() + 1e-9)

BPM = 92; B = 60 / BPM
def tone(freqs, dur, dec=1.2):
    t = np.arange(int(dur * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * dec) + 0.3 * np.sin(4 * np.pi * f * t) * np.exp(-t * 3) for f in freqs)
    return s * np.minimum(1, t / 0.01)
def kick():
    t = np.arange(int(.3 * SR)) / SR
    return np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-t * 35)) / SR) * np.exp(-t * 9)
def noise(d, dec, hp=True, seed=1):
    t = np.arange(int(d * SR)) / SR; x = np.random.default_rng(seed).standard_normal(len(t))
    if hp: x = x - np.convolve(x, np.ones(4) / 4, 'same')
    return x * np.exp(-t * dec)
CH = [[220.0, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 349.23], [164.81, 207.65, 246.94, 329.63]]
SUB = [55.0, 43.65, 49.0, 41.2]
card = [(a, b) for (a, b), s in zip(shots, S + [S[-1]]) if s.get("cam") == "card"]
music = np.zeros(n)
for b in range(int(END / B) + 1):
    at = b * B
    in_card = any(a <= at < e for a, e in card)
    if b % 4 == 0:
        add(music, tone(CH[(b // 4) % 4], 4 * B) * 0.11, at)
        add(music, np.tanh(tone([SUB[(b // 4) % 4]], 4 * B, 0.8) * 1.5) * 0.35, at)
    if in_card: continue
    if b % 4 == 0 or b % 8 == 6: add(music, kick() * 0.8, at)
    if b % 4 == 2: add(music, noise(.15, 25, seed=2) * 0.35, at)
    add(music, noise(.04, 90, seed=3) * 0.18, at + B / 2)
fade = np.minimum(1, np.minimum(np.arange(n) / SR / 0.5, (END - np.arange(n) / SR) / 1.2))
music *= fade
env = np.convolve(np.abs(voice), np.ones(4410) / 4410, 'same')
duck = 1 - 0.6 * np.clip(env / (env.max() * 0.2 + 1e-9), 0, 1)
sfx = np.zeros(n)
wh = noise(.35, 0, hp=False, seed=9); wh = np.convolve(wh, np.ones(10) / 10, 'same') * np.sin(np.pi * np.arange(len(wh)) / len(wh)) ** 2
def cling():
    t = np.arange(int(.35 * SR)) / SR
    return (np.sin(2 * np.pi * 2093 * t) + .6 * np.sin(2 * np.pi * 3136 * t)) * np.exp(-t * 12) * 0.25
def boom():
    t = np.arange(SR) / SR
    return np.tanh(np.sin(2 * np.pi * np.cumsum(35 + 60 * np.exp(-t * 6)) / SR) * np.exp(-t * 3) * 2) * 0.7
for i, ((a, b), s) in enumerate(zip(shots, S + [S[-1]])):
    if i: add(sfx, wh, a - 0.18, 0.35)
    if s.get("coins"):
        for k in range(3): add(sfx, cling(), a + (10 + k * 7 + 8) / FPS, 0.8)
    if s.get("sign") == 2: add(sfx, boom(), a + 11 / FPS, 0.8)
    if s.get("stamp"): add(sfx, boom()[: SR // 3], a + 0.55, 0.6)
    if s.get("cam") == "card":
        t = np.arange(int((b - a) * SR)) / SR
        rew = np.sin(2 * np.pi * np.cumsum(900 - 700 * t / (b - a)) / SR) * 0.12 * np.sin(np.pi * t / (b - a))
        add(sfx, rew, a)
mix = voice + music * 0.6 * duck + sfx
mix = np.tanh(mix * 0.85) * 0.9
with wave.open("audio.wav", "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())

# ---------------- video ----------------
def draw_words(img, lines_words, size, y, age):
    s = 1 + 0.22 * max(0, 1 - age / 0.12)
    f = ImageFont.truetype(F_BLACK, int(size * s)); d = ImageDraw.Draw(img)
    sp = d.textlength(" ", font=f)
    # each entry in lines_words is one visual line: [word, color]
    yy = y
    for w, c in lines_words:
        tw = d.textlength(w, font=f); x = W / 2 - tw / 2
        if c in ("r", "g"):
            d.rounded_rectangle([x - 18, yy - size * .62, x + tw + 18, yy + size * .6], 18, fill=COLS[c])
            d.text((x, yy), w, font=f, fill=(255, 255, 255), anchor="lm")
        else:
            d.text((x, yy), w, font=f, fill=COLS.get(c, (255, 255, 255)), anchor="lm", stroke_width=int(size * .09), stroke_fill=(0, 0, 0))
        yy += size * 1.18

STAMP_COL = {"MYTHOS": (250, 160, 20), "FALSCH": (225, 40, 40), "FAKT": (30, 180, 90), "RICHTIG": (30, 180, 90)}
def draw_stamp(img, word, age):
    col = STAMP_COL.get(word, (225, 40, 40))
    f = ImageFont.truetype(F_BLACK, 120); d0 = ImageDraw.Draw(img)
    tw = d0.textlength(word, font=f)
    st = Image.new("RGBA", (int(tw) + 110, 210), (0, 0, 0, 0)); d = ImageDraw.Draw(st)
    d.rounded_rectangle([8, 8, st.width - 8, 202], 26, outline=col + (255,), width=14)
    d.text((st.width / 2, 108), word, font=f, fill=col + (255,), anchor="mm")
    sc_ = 1 + 1.2 * max(0, 1 - age / 0.12)
    st = st.rotate(-12, expand=True, resample=Image.BICUBIC)
    st = st.resize((int(st.width * sc_), int(st.height * sc_)), Image.BICUBIC)
    img.alpha_composite(st, (int(W / 2 - st.width / 2), int(640 - st.height / 2)))

def grade(im, g):
    im = ImageEnhance.Brightness(im).enhance(1.22); im = ImageEnhance.Color(im).enhance(1.35); im = ImageEnhance.Contrast(im).enhance(1.08)
    if g == "cold": im = ImageEnhance.Brightness(Image.blend(im, Image.new("RGB", im.size, (30, 50, 120)), 0.28)).enhance(0.88)
    if g == "gold": im = Image.blend(im, Image.new("RGB", im.size, (255, 190, 90)), 0.15)
    return im

frames = sorted(glob.glob("frames/f_*.png"))
nf = int(END * FPS)
assert len(frames) >= nf - 2, (len(frames), nf)
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-i", "audio.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                       "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", "final.tmp.mp4"], stdin=subprocess.PIPE)
big = ImageFont.truetype(F_BLACK, 112); small = ImageFont.truetype(F_MED, 34); mid = ImageFont.truetype(F_BLACK, 64)
for fi in range(nf):
    t = fi / FPS
    si = max(i for i, (a, b) in enumerate(shots) if a <= t + 1e-6)
    a, b = shots[si]; s = S[si] if si < len(S) else {"cam": "end"}
    if s.get("cam") == "card":
        im = Image.new("RGB", (W, H), (8, 10, 20)); d = ImageDraw.Draw(im)
        txt = s["card"]; k = int(len(txt) * min(1, (t - a) / 0.8))
        d.text((W / 2, H / 2), txt[:k], font=big, fill=(255, 255, 255), anchor="mm")
        # rewind scanlines
        if "VORHER" in txt and int(t * 12) % 2 == 0: d.text((W / 2, H / 2 + 140), "◀◀", font=mid, fill=(250, 204, 21), anchor="mm")
        im = im.convert("RGBA")
    else:
        im = Image.open(frames[min(fi, len(frames) - 1)]).convert("RGB").resize((W, H), Image.BICUBIC)
        im = grade(im, S[si]["grade"] if si < len(S) else "gold").convert("RGBA")
    if si and t - a < 0.07:
        im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(100 * (1 - (t - a) / 0.07)))))
    if si < len(S) and s.get("txt"):
        lines = [(w, c) for w, c in s["txt"]]
        size = 108 if max(len(w) for w, _ in lines) <= 12 else 92
        draw_words(im, lines, size, 300, t - a)
    if si < len(S) and s.get("stamp") and t - a >= 0.55:
        draw_stamp(im, s["stamp"], t - a - 0.55)
    if si >= len(S):  # end card overlay
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        p = min(1, (t - a) / 0.3)
        d.rounded_rectangle([140, 1240, W - 140, 1560], 40, fill=(10, 12, 25, int(225 * p)))
        d.text((W / 2, 1330), "FOLG MIR!", font=big, fill=(250, 204, 21, int(255 * p)), anchor="mm")
        d.text((W / 2, 1440), "@knowtomoney67", font=mid, fill=(255, 255, 255, int(255 * p)), anchor="mm")
        d.text((W / 2, 1515), "Allgemeine Infos – keine Anlageberatung", font=small, fill=(180, 185, 200, int(255 * p)), anchor="mm")
        im.alpha_composite(ov)
        draw_words(im, [tuple(x) for x in S[-1].get("txt", [])], 92, 300, 1)
    ff.stdin.write(im.convert("RGB").tobytes())
ff.stdin.close(); ff.wait()
os.replace("final.tmp.mp4", "final.mp4"); print("ok")
