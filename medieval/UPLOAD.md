# Medieval – Hochladen & Einplanen

Nur nach Elias' „Ja“. Kanal-Daten:
- YouTube „Medieval“ @FourKingdomsIsle, Kanal-ID `UCZO8ClVeF-sh6SLjN8IQkEw` (Claude lädt hoch, eingebauter Browser der Claude-Desktop-App auf elias-pc)
- TikTok @fourkingdomsisle (Elias lädt selbst hoch)

## YouTube (Browser-Tools `Claude_Browser__*`)
1. MP4 kurz ins Repo: `videos/medieval-<slug>.mp4` committen + pushen. Öffentliche URL:
   `https://raw.githubusercontent.com/knowtomoney-67/knowtomoney-videos/main/videos/medieval-<slug>.mp4`
2. Browser: `https://studio.youtube.com/channel/UCZO8ClVeF-sh6SLjN8IQkEw/videos/short` öffnen. Prüfen, dass oben der Kanal „Medieval“ aktiv ist (nicht Knowtomoney/Footballfacts67).
3. Button „Videos hochladen“ **anklicken** (Dialog öffnen; window.open/URL-Parameter funktionieren nicht).
4. Per `javascript_tool` die Datei setzen:
   ```js
   const inp=document.querySelector('ytcp-uploads-file-picker input[type=file]');
   const b=await (await fetch(URL)).blob();
   const dt=new DataTransfer(); dt.items.add(new File([b],'video.mp4',{type:'video/mp4'}));
   inp.files=dt.files; inp.dispatchEvent(new Event('change',{bubbles:true}));
   ```
5. Titel: Textbox „Gib einen Titel ein…“ anklicken, Strg+A, tippen (Titel endet mit ` #shorts`). Beschreibung: Textbox „Erzähle Nutzern…“ (Text + „Voice and animation are AI-generated.“ + Hashtags).
6. „Nein, es ist nicht speziell für Kinder“ anklicken, „Mehr anzeigen“ anklicken, dann per JS die Radios `VIDEO_PAID_PRODUCT_PLACEMENT_NO` und `VIDEO_HAS_ALTERED_CONTENT_YES` klicken (`tp-yt-paper-radio-button[name=…]`).
7. 3× `document.querySelector('ytcp-uploads-dialog #next-button').click()` → Sichtbarkeit.
8. „Veröffentlichungszeitpunkt festlegen“ anklicken → Datum prüfen (TT.MM.JJJJ), Zeitfeld anklicken → Option „07:00“ bzw. „12:00“ per `find` wählen, Zeitzone „(GMT+0100) Ortszeit“ → Button „Veröffentlichungszeitpunkt festlegen“.
9. Kontrolle in der Shorts-Liste: Status „Geplant“ mit richtigem Datum. Doppelte Entwürfe gibt es nur bei mehrfachem Datei-Setzen – dann den Entwurf erst nach Elias' OK löschen.
10. Datei aus `videos/` wieder löschen, pushen. Eintrag in `medieval/posted.json`.
Ist die Desktop-App offline (Browser-Tools nicht erreichbar): Elias Bescheid geben, MP4 schicken, nicht stillschweigend überspringen.

## TikTok (Elias lädt selbst hoch)
- `device_commit_files` nach `C:\Users\weiss\Desktop\Claude\Medieval\`:
  - `<YYYY-MM-DD> <HHMM> - <Titel>.mp4` (z. B. `2026-12-05 0700 - The worst job.mp4`, kein Doppelpunkt!)
  - `<YYYY-MM-DD> <HHMM> - <Titel> - Caption.txt` mit: Uhrzeit zum Einplanen, Caption, 5–7 Hashtags, Hinweis „KI-generierte Inhalte einschalten“.
- Ist der Ordner nicht verbunden: MP4 + Caption per SendUserFile schicken.
- Dateinamen ohne Sonderzeichen (nur Buchstaben, Ziffern, Leerzeichen, `. _ -`).
