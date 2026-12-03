"""Render the video in the work dir: python3 render.py  -> final.mp4 (needs script.json, timing.json, v*.wav, mix.wav)."""
import os, subprocess, sys
from multiprocessing import Pool
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import ktm
FPS = 30
NF = int(ktm.DUR * FPS)
PARTS = 6
def part(k):
    a = NF * k // PARTS; b = NF * (k + 1) // PARTS
    tmp = f"part{k}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(ktm.frame(f / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.rename(tmp, f"part{k}.mp4")
    return k
if __name__ == "__main__":
    with Pool(2) as pool:
        for k in pool.imap_unordered(part, range(PARTS)):
            print("part", k, flush=True)
    open("list.txt", "w").write("".join(f"file 'part{k}.mp4'\n" for k in range(PARTS)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "video.mp4"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "video.mp4", "-i", "mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "final.mp4"], check=True)
    print("final.mp4", round(ktm.DUR, 2), "s")
