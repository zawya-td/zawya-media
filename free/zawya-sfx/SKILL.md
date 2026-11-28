---
name: zawya-sfx
description: Synthesise sound effects for short videos in code, with no samples and nothing to license. Writes a cue sheet (whooshes, impacts, clicks, chimes, risers, sparkles, beds such as pad, wind or surf), renders it to a WAV with sfx.py, and can lay a voice-over on top with the beds ducked under it. Use when the user wants sound effects or sound design for a reel, Short, TikTok or Remotion video, says "add SFX", "make a whoosh", "sound for my transitions", or asks for royalty-free effects.
---

# zawya-sfx · مؤثرات صوتية بالكود

Every sound is generated mathematically (filtered noise, sine sweeps, decays), so there is no sample library and no licence to worry about. Requires Python 3 + numpy.

## How to use
1. **Read the video's beats.** List every visible event with its time in seconds: cuts, transitions, a title landing, a card opening, a number counting, the logo.
2. **Write a cue sheet** (`cues.json`): one event per visible change, and one bed for the whole length. Rules that make it sound designed, not random:
   - a **whoosh/whip** on every transition, panned in the direction of the motion;
   - an **impact** when a big title or number lands (one or two per video, not more);
   - **click/tick** for UI moments (typing, cards, counters);
   - a **chime** for a reveal or a ✓, a **riser** leading 1 s into the climax;
   - a quiet **pad** under everything; keep effects sparse during the voice.
3. **Render:**
   ```bash
   python3 sfx.py cues.json sfx.wav
   python3 sfx.py cues.json mix.wav --voice line1.wav@0.15 --voice line2.wav@4.3
   ```
4. **Mux with the video** (ffmpeg): `ffmpeg -i video.mp4 -i mix.wav -c:v copy -c:a aac -shortest final.mp4`
5. Listen once at phone volume: effects should sit about 6 dB under the voice.

See `example-cues.json` for every event kind. Kinds and options are listed at the top of `sfx.py`.

MIT © 2026 ZAWYA · @zawya.td · فكّر مرة ثانية.
