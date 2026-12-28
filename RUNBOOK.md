# העולם של נועם — daily run (Ori is not asked anything about videos)

Repo: github.com/oriafiasdev/noam-world, branch claude/project-thread-yljbtz (clone at /home/user/noam-world).
Voices: Microsoft Edge neural Hebrew voices (engine/voices.py casting). Microsoft is blocked in the Claude
sandbox, so GitHub Actions (.github/workflows/tts.yml) makes the clips into cache/edge/*.mp3 on every push
that touches episodes/ and commits them back. Rendering happens locally.

1. Setup: `pip install --break-system-packages numpy pillow` (Pillow with raqm for RTL), ffmpeg.
2. Read BIBLE.md, data/state.json (Noam height level, next ids, slots), data/log.json.
3. Write the day's 2 long episodes (3–5 min, 16:9) and 1 Short (45–90 s, 9:16) as episodes/epNNN.py / sNNN.py,
   copying ep001/ep002/s001. `start_level` from state.json. Lines are `say=[char, text]`; an optional third
   item in Hebrew with niqqud overrides what the voice reads (use for words the voice misreads).
4. `git add episodes && git commit && git push`, then wait for the "voices" workflow run on the branch to finish
   (`gh api repos/oriafiasdev/noam-world/actions/runs?per_page=1`), then `git pull`.
   `python3 engine/edge_gen.py episodes/X.py --dry` lists clips still missing.
5. QA stills: `python3 engine/render.py episodes/X.py --stills t1,t2`. Render: `python3 engine/render.py episodes/X.py`
   (exits 2 listing lines without voice). Thumbnail: `python3 engine/thumb.py videos/X.mp4 <sec> "<l1>" "<l2>" thumbs/X.jpg 0.25`.
6. Zernio: create_media_upload → curl PUT file → complete_media_upload. create_post: platforms=[{platform:youtube,
   accountId:6b326d1fed711c3d97de41d7, platformOptions:{title, visibility:public, madeForKids:true,
   containsSyntheticMedia:false, categoryId:'23'}}], mediaItems=[{type:video,url,thumbnail}], content=description,
   tags, scheduledFor local, timezone Asia/Jerusalem, externalId=id, idempotencyKey=noam-<id>-<date>.
   list_posts first to avoid duplicates. NEVER account 6b1f03cb1f66a183c534111a (Blorp Toons).
7. Slots (Asia/Jerusalem): Short 14:00, long 16:30 and 18:30. Ori (Dec 28): never ask approval for videos.
8. Update data/log.json and data/state.json, commit, push.
