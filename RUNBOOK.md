# העולם של נועם — daily run (Ori is not asked anything about videos)

Since Dec 29, 2026 the channel posts ONE 3D video a day (Ori's choice, Dec 28), ~90–100 s, 16:9, at 17:00 Asia/Jerusalem.
Each daily run makes the NEXT day's episode, so there is always one day of buffer.
The old 2D engine (engine/render.py, episodes/) is retired except for the voice code.

Repo: github.com/oriafiasdev/noam-world (public, so GitHub Actions minutes are free), branch claude/project-thread-yljbtz,
clone at /home/user/noam-world.

## Tools
- Voices: Microsoft Edge Hebrew voices, casting in engine/voices.py (Noam = Avri-based "B", picked by Ori). The
  `voices` workflow makes clips into cache/edge on every push touching episodes3d/ and commits them back.
- 3D: Blender as a Python module (`pip install --break-system-packages bpy==5.3.1`), Cycles CPU, fast GI.
  anim3d/lib3d.py = characters (noam, yoav, maayan, roi, dad, mom), the world (Noam's mug house 'room',
  the top-rack 'street', sky with clouds by mood happy/sad/gray). anim3d/director.py = episode -> animation + camera.
- Render: workflow `render3d` (20 machines in parallel) starts when anim3d/render-request.txt changes
  (`episode=episodes3d/e3dNNN.py`, `samples=14`, `res=100`). ~100 s of video takes about 2–3 hours; runs queue, never cancel each other.
  It commits anim3d/video/<id>.mp4 and <id>.json (with end_level).

## Steps
1. Read BIBLE.md (characters, rules, fixed opening and closing lines, kid-safety rules), data/state.json
   (noam_level, next_3d id), data/log.json (avoid repeating situations).
2. Write episodes3d/e3dNNN.py by copying e3d001.py. Format: scenes [{place: 'room'|'street', cast: {char: (x, y[, z])},
   beats: [...]}]. Beat keys: say=[char, text] (+ to=char|'cam', cam='close'|'two'|'wide'|'low'), walk=char + to=(x,y)
   [+ run], do=action or [(action, who)], who=, with=, sky=True (cloud cutaway), pause=sec.
   Actions: wave point_up point think jump shrug high_five coin slap shock laugh nod shake look_up float land spin freeze.
   Room area: x -1.0..1.6, y -0.6..1.0 (bed at x<-1.05, desk at x>1.05,y>0.8); door at (0, 2.3).
   Street: noam enters at (0, 3.35); action around y 5.5–7, x -2..2. Keep 2–4 characters per scene.
   Target 90–100 s (`python3 anim3d/director.py episodes3d/e3dNNN.py --info`). start_level = state noam_level.
3. Commit + push; wait for the `voices` run to finish; `git pull`; `python3 engine/edge_gen.py episodes3d/e3dNNN.py --dry`
   must say 0 missing.
4. Framing check: `python3 anim3d/director.py episodes3d/e3dNNN.py --still f1,f2,... --res 25 --samples 6`
   (stills in anim3d/out/<id>/), look at them, fix positions/cam presets.
5. Edit anim3d/render-request.txt to the new episode, push, wait for `render3d` (check with
   `gh api repos/oriafiasdev/noam-world/actions/runs?per_page=3`), `git pull`.
6. Thumbnail: `python3 engine/thumb.py anim3d/video/<id>.mp4 <sec> "<line1>" "<line2>" thumbs/<id>.jpg 0.25`.
7. Zernio: create_media_upload -> curl PUT -> complete_media_upload for video and thumbnail.
   create_post: platforms=[{platform:youtube, accountId:6b326d1fed711c3d97de41d7, platformOptions:{title,
   visibility:public, madeForKids:true, containsSyntheticMedia:false, categoryId:'23'}}], mediaItems=[{type:video,url,thumbnail}],
   content=description, tags, scheduledFor '<next day>T17:00', timezone Asia/Jerusalem, externalId=<id>,
   idempotencyKey=noam-<id>. list_posts with externalId first to avoid duplicates.
   NEVER account 6b1f03cb1f66a183c534111a (Blorp Toons). Ori (Dec 28): never ask approval for videos.
8. Update data/log.json and data/state.json (noam_level = end_level from the json, next_3d), commit, push.
   If the render fails or can't finish, say so to the coordinator; the buffer covers one day.

- A beat can take `voice='<char>'` to speak with another character's voice (used for the sneeze voice-swap rule).
- Camera: a walk beat uses the 'follow' camera unless it has `cam=`. In the street, send exits toward -x (e.g. (-3.4, 8.6)); if someone is floating nearby, give the walk `cam='wide'`.
