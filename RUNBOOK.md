# העולם של נועם — daily run (for the routine; Ori is not asked anything)

Everything lives in /mnt/project-files/noam-world (no git repo yet: GitHub refused repo creation from this session; Ori would need to create an empty private repo `noam-world` if a repo is wanted).

1. Setup: `apt-get install -y espeak-ng mbrola mbrola-hb1` (Hebrew TTS, offline), `pip install --break-system-packages numpy pillow` (Pillow must have raqm for RTL). ffmpeg required.
2. Read BIBLE.md, data/state.json (Noam's current height level, next ids, slots), data/log.json.
3. Write tomorrow's 2 long episodes (3–5 min, 16:9) and 1 Short (45–90 s, 9:16) as `episodes/epNNN.py` / `episodes/sNNN.py`, copying ep001/ep002/s001. Set `start_level` from state.json. Every line: [char, Hebrew text, pronunciation in espeak phoneme notation (S=sh, x=ch, ts, j=y, ' before stressed syllable)].
4. QA: `python3 engine/render.py episodes/X.py --stills t1,t2,...` and look at the stills; check `[tts]` warnings. Render: `python3 engine/render.py episodes/X.py` → videos/X.mp4 (~2.5 min per long episode on 4 cores). Thumbnail: `python3 engine/thumb.py videos/X.mp4 <sec> "<line1>" "<line2>" thumbs/X.jpg 0.25`.
5. Upload via Zernio: create_media_upload → curl PUT the file to uploadUrl → complete_media_upload. Use the returned url.
6. create_post: platforms=[{platform:youtube, accountId:6b326d1fed711c3d97de41d7, platformOptions:{title, visibility:public, madeForKids:true, containsSyntheticMedia:false, categoryId:'23'}}], mediaItems=[{type:video, url, thumbnail}], content=description, tags, scheduledFor local time, timezone Asia/Jerusalem, externalId=episode id, idempotencyKey=noam-<id>-<date>. Before posting, list_posts with externalId to avoid duplicates. NEVER use account 6b1f03cb1f66a183c534111a (Blorp Toons).
7. Ori said (Dec 28): never ask him for approval for these videos; publish on the fixed slots (Short 14:00, long 16:30 and 18:30 Asia/Jerusalem).
8. Update data/log.json (post id, time, status) and data/state.json (noam_level = end level, next ids).
