"""python3 deliver.py NAME "<YYYY-MM-DD>" "<HHMM>" "<short title>" "<yt title>" "<caption/hashtags>" ["<yt description>"]
Copies final.mp4 + caption to /mnt/user-data/outputs, makes contact sheet, records in prebuilt.json."""
import sys, json, os, shutil, subprocess
name, date, hhmm, short, yt_title, caption = sys.argv[1:7]
desc = sys.argv[7] if len(sys.argv) > 7 else caption
src = f"/home/claude/kv/out/{name}/final.mp4"
os.makedirs("/mnt/user-data/outputs/vorrat", exist_ok=True)
base = f"{date} {hhmm} - {short}"
dst = f"/mnt/user-data/outputs/vorrat/{base}.mp4"
shutil.copy(src, dst)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vf", "fps=1/6,scale=180:320,tile=11x1", "-frames:v", "1", f"/home/claude/kv/out/{name}/check.jpg"])
cap = f"TIKTOK - {date} um {hhmm[:2]}:{hhmm[2:]} einplanen, 'KI-generierte Inhalte' einschalten\n\n{caption}\n"
open(f"/mnt/user-data/outputs/vorrat/{base} - Caption.txt", "w").write(cap)
pj = "/home/claude/knowtomoney-videos/medieval/prebuilt.json"
data = json.load(open(pj)) if os.path.exists(pj) else []
data = [d for d in data if d["name"] != name]
data.append({"name": name, "date": date, "slot": f"{hhmm[:2]}:{hhmm[2:]}", "file": f"Vorrat\\{base}.mp4",
             "caption_file": f"Vorrat\\{base} - Caption.txt", "yt_title": yt_title, "yt_description": desc,
             "tiktok_caption": caption, "duration": round(dur, 1), "youtube": None})
data.sort(key=lambda d: (d["date"], d["slot"]))
json.dump(data, open(pj, "w"), indent=1, ensure_ascii=False)
print(dst, round(dur, 1), "s", round(os.path.getsize(dst) / 1e6, 1), "MB")
