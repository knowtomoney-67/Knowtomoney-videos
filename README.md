# Knowtomoney – Video-Pipeline

Werkzeuge, mit denen Claude die Shorts für @knowtomoney67 / @knowtomoney-67 baut.

- `setup.sh` – installiert Blender (bpy), Piper und die Stimme „Thorsten“
- `pipeline/tts.py` – Sprechertext → Thorsten-Audio + Timing (`script.json` → `timing.json`)
- `pipeline/scene_base.py` + `pipeline/scene.py` – 3D-Szene (Zimmer, Figuren Tim/Max, Props, Kameras) in Blender
- `pipeline/post.py` – Farblook, Texte, Musik, Soundeffekte, Endkarte → `final.mp4`
- `example/script.json` – Beispiel „Max im Dispo“
- `data/posted.json` – Liste der geposteten Videos (gegen Wiederholungen)
- `videos/` – nur kurz, bis vidIQ das Video geholt hat; danach wieder gelöscht
