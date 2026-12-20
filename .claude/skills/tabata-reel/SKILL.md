---
name: tabata-reel
description: Edit @mellazlan's Tabata / home workout videos into an Instagram reel in her approved format (title + 3-2-1-GO countdown, 20 s work / 10 s rest timer with beeps, move list, NEXT clip, follow CTA, "BUAT 4 SET" + "Komen DONE" ending, end card). Use when she sends a workout video (Drive link or upload) and asks to edit / render it.
---

# Tabata workout reel (Mell Azlan format)

Talk to her in casual Malay. Move names on screen are English. Don't show commands.

## Her rules (all asked for by her, 2026-12-17 → 2026-12-19)

**Start**
- Title on screen from frame 0 (it is the cover): Anton dark brown `TITLE1` / `TITLE2`, cream pill subtitle (spell **"Peha"**, not "Paha").
- Don't cut tight to GO: start 3 s before the first GO and show **3, 2, 1, GO!** with beeps.
- Song **loud** during the countdown (to catch attention). Never muffle the start.
- **Comment CTA in the first ~4 s** (frame 0 until 1 s after GO), bottom band: `cta_main` (+ optional `cta_sub`). Default `KOMEN "DONE" BILA DAH HABIS`; for an offer reel use e.g. `KOMEN "TABATA"` / `aku DM jadual 7 hari percuma`. Reason: on the Lower Body reel almost nobody watched past ~20 s, so the end-of-video "Komen DONE" was never seen (0 comments from 1,248 views).
- Then "FOLLOW @mellazlan / untuk lebih banyak workout di rumah" for 5 s, plus a small follow pill in rest 2.
- Filming tip to pass on: during the 3-2-1 countdown she should already move a little (march in place, shake out) so the first frame isn't static — skip rate rose to 45% once the reel reached cold audiences.

**Workout**
- Tabata = **20 s work / 10 s rest**. Find GO times from when she starts moving, not only from the song: her songs rise ~2.5 s before GO, which once made the rest look like 7.5 s.
- Timer top-right: brown WORK, green REST, red for the last 3 s. 3 short beeps in the last 3 s plus a long beep at every GO / REST.
- Move list top-left (current move = brown pill). Same move on each side = same name with `(LEFT)` / `(RIGHT)`.
- NEXT clip of the next move during each rest.
- Song loud in work, lower + muffled in rests. Clean the audio (wind, clothes rustle, shoe noise) and normalise to about -14 LUFS.
- Remove phone notification sounds (find them on a spectrogram: sharp broadband click).

**End**
- After the last round: **"BUAT 4 SET"** + pill "Dah habis? Komen DONE 💪🏻". Keep on-screen text short; "repeat video ni 3x lagi" goes in the caption.
- End card "REPEAT & FOLLOW FOR MORE !" + cream pill "@mellazlan" over her thumbs-up close-up.
- Cut the last clip where she reaches for the phone to stop recording. Muffle the outro audio to hide shoe/pants noise.

**Layout (Instagram safe zone)**
- 1080×1920. Keep text out of top 220 px, bottom 420 px (y > 1500) and right 130 px between y 900–1500.
- Keep everything **at least 100 px from the left and right edges** (x 100–980): Instagram crops ~40 px each side on tall phones.
- Titles must not cover her face or body.

## Steps

1. Download the video into its own folder (public Drive links work with
   `curl -L "https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t"`).
2. Make contact sheets (`fps=1/2.5,tile`) to see the moves; name each move in English.
3. Find GO / REST times: song muffle switches (energy above 4.5 kHz) + her movement (frame differences). Work blocks must be 20 s, rests 10 s.
4. Find where the close-up starts (`card_start`) and where she reaches for the phone (`end`). Check for notification clicks.
5. **Explain to her what you understood (moves, timing, start/end cuts, anything odd) and wait for her OK before the full render.**
6. Write a config like `example_lower_body.json`, then preview frames:
   `python3 -I scripts/render_tabata.py cfg.json prev/p 0.3,3.3,25,114`
   and check them with the unsafe zones and the 100 px side margins marked.
7. Full render: `python3 -I scripts/render_tabata.py cfg.json OUT.mp4` (about 3 min for 2 min of video). Delete the `OUT.mp4*.wav` temp files after.
8. Send the video with a caption draft whose **first line carries the comment CTA** (same keyword as `cta_main`), then title line, "Buat 4 set: repeat video ni 3x lagi", move list, save + follow line, hashtags. Also give a comment for her to post and pin (e.g. "Siapa nak jadual 7 hari? Komen TABATA 👇🏻"). Then remind her of the next step in her IG grid plan.

## Config keys

| key | meaning |
|---|---|
| `src` | source video path |
| `work` | `[[go, rest_start], ...]` source seconds, one per round |
| `moves` | English move names, one per round |
| `end` | source second to stop (before the phone grab) |
| `card_start` | source second the end card starts (thumbs-up close-up) |
| `notifications` | optional `[[a, b], ...]` source seconds to clean |
| `start` | optional, default 3 s before the first GO |
| `cta_main`, `cta_sub` | optional early comment CTA (default `KOMEN "DONE" BILA DAH HABIS`, no sub line) |
| `title1`, `title2`, `subtitle`, `sets_text` | optional text (defaults: LOWER BODY / TABATA 2 MINIT / Peha & punggung • tanpa alat / BUAT 4 SET) |

Needs ffmpeg, numpy and Pillow (with raqm), Inter font (`/usr/share/fonts/opentype/inter`) and Noto Color Emoji. Anton is bundled in `scripts/`.
