import sys, os, subprocess, importlib
from multiprocessing import Pool

mod = sys.argv[1]      # ep1 / info1
name = sys.argv[2]     # EP1 / INFO1
out = os.path.expanduser(f"~/kv/out/{name}")
FPS = 30
M = importlib.import_module(mod)
NF = int(M.DUR * FPS)
PARTS = 6


def part(k):
    a = NF * k // PARTS; b = NF * (k + 1) // PARTS
    tmp = f"{out}/part{k}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(M.frame(f / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.rename(tmp, f"{out}/part{k}.mp4")
    return k


if __name__ == "__main__":
    with Pool(2) as pool:
        for k in pool.imap_unordered(part, range(PARTS)):
            print("part", k, flush=True)
    with open(f"{out}/list.txt", "w") as f:
        for k in range(PARTS):
            f.write(f"file 'part{k}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{out}/list.txt", "-c", "copy", f"{out}/video.mp4"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}/video.mp4", "-i", f"{out}/mix.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", f"{out}/final.mp4"], check=True)
    print("done", NF)
