# Medieval / Four Kingdoms (englischer Shorts-Kanal)

- `engine/` – Video-Pipeline (Voxel-Insel, Ryan-Stimme, Musik, Render). Setup: `bash medieval/engine/setup.sh` → installiert nach `~/kv`.
- `examples/` – Vorlagen: `info1.py` + `info1_script.json` (Info-Video), `ep1.py` + `ep1_script.json` (Serie Folge 1)
- `videoplan.json` – Tagesplan (Tag 1 = 04.12.2026): 07:00 Info, 12:00 Mitmach (Tag 1–7) / Serie (ab Tag 8)
- `posted.json` – was schon gepostet/eingeplant ist
- `state.json` – Spielstand Four Kingdoms (nur echte gezählte Kommentare)
- `UPLOAD.md` – YouTube-Upload über den Browser, TikTok-Übergabe an Elias

Ablauf pro Video: Skript (`~/kv/scripts/<NAME>.json`) → `python3 ~/kv/tts.py <NAME> scripts/<NAME>.json` (voice end ≥ 61 s) → Szenen-Modul (Kopie von info1.py/ep1.py) → Probebilder → `python3 ~/kv/audio.py <NAME> <stamp-zeiten>` → `python3 ~/kv/render.py <modul> <NAME>` → `~/kv/out/<NAME>/final.mp4`.
