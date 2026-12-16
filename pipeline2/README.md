# pipeline2 – Knowtomoney im Voxel-Look (seit Dez. 2026)

Gleicher Stil wie der Mittelalter-Kanal: bunte isometrische Voxel-„Geldinsel“, Tim (weiß) und Max (orange) als Voxel-Figuren,
dicke weiße Titel, farbige Wortkästen (r/g/y), Untertitel, Zähler-Boxen, Stempel, Kommentar-Blasen, Ranglisten, Türen.
Rendert mit PIL (kein Blender): ~1,5 Min. für ein 65-s-Video.

## Ablauf (im Arbeitsordner)
1. `script.json` schreiben (Muster: `example/script2.json`)
2. `python3 ~/knowtomoney-videos/pipeline/tts.py 1.08` → `timing.json` + `v*.wav` (Thorsten). voice end muss ≥ 58 s sein (mit Endkarte > 61 s).
3. Probebilder: `PYTHONPATH=~/knowtomoney-videos/pipeline2 python3 -c "import ktm; ktm.frame(5).save('f.jpg')"`
4. `python3 ~/knowtomoney-videos/pipeline2/audio.py` → `mix.wav`
5. `python3 ~/knowtomoney-videos/pipeline2/render.py` → `final.mp4`

## script.json – Felder pro Zeile
- `t` Sprechertext (Pflicht)
- `shot`: `map` | `bank` | `home_max` | `home_tim` | `shop` | `office` | `duo`
- `grade`: `none` | `cold` (Max-Problem) | `gold` (Tim-Erfolg) | `night` (Nacht/Silvester)
- `txt`: Titelzeilen oben, max. 2 Zeilen à 1–3 Wörter: `[["MAX, 23:", null], ["IM DISPO", "r"]]` (Farbe null/r/g/y)
- `tim` / `max`: Pose `idle` | `sad` | `happy` | `shock` | `thumbs` | `wave` | `walk` (weglassen = nicht im Bild)
- `stat`: `["LABEL", "1.200 €", "r"]` – Zähler-Box unten, Zahl zählt hoch
- `count`: `[0, 150000, "€"]` – große Zahl in der Mitte zählt hoch
- `stamp`: `["FALSCH", "r"]` – Stempel (Mythos/Fakt)
- `stamp_y`: Höhe des Stempels (Standard 760; 620 = über dem Namensschild)
- `sub`: abweichender Untertitel-Text, z. B. Ziffern statt ausgeschriebener Zahlen
- `comment`: `["lisa.spart", "Text"]` – nachgebaute Kommentar-Blase (erfundene Namen, keine echten Nutzer)
- `comment_y`: Höhe der Kommentar-Blase (Standard 760; 600 = über den Namensschildern)
- `bars`: `[["NOTGROSCHEN", 95, "g"], ...]` – Rangliste (max. 4)
- `doors`: 3, optional `open`: Index – Tür-Auswahl
- `coins`: Anzahl Münzen im Stapel · `piggy`: true – Sparschwein
- `fireworks`: true – bunte Feuerwerks-Explosionen im Hintergrund
- `split`: true – geteilter Bildschirm (links Max kalt, rechts Tim gold); `labels`: `["links", "rechts"]` – Schild pro Hälfte (rot/grün)
- `card`: "3 MONATE VORHER" – Zwischentitel über abgedunkeltem Bild
Endkarte „FOLG MIR! @knowtomoney67 / Allgemeine Infos – keine Anlageberatung“ kommt automatisch.
