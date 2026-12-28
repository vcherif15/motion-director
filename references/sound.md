# Sound

## Effects
All effects are real recordings (CC0). Never synthesise one: a computed click is what sounds like a robot. The shots place them; the same sound never comes twice in the same take, each has three.
Change them in film.json: `"mute": ["tick"]` takes a sound out, `"sfx": -4` all quieter, `"cues": [[3.2, "stamp", -8]]` adds one at a film second.
| touched thing | sounds |
|---|---|
| finger, screen | click tap tick button key type pop bubble snap switch |
| paper, pen, camera | paper flip rip pen stamp shutter glitch |
| weight | drop domino hit thud slam clunk boom |
| air | swish swipe whip whoosh whoosh_long down riser shimmer |
A sound belongs to something visible. Bigger is lower. The landing is heard, not the fall. If the brief says "UI sounds only", leave `music` out; then silence is part of the film.
The user's own or your tool's recordings: 48 kHz WAV into `film/assets/sound/`, used by name in `cues`.

## Music
`"music": {"style": "air", "db": -13, "minor": false, "key": "A", "drop": 5.4}` plays recorded instruments on the `bpm` of the film. `drop` = second where it opens up: put it on the turn. Styles: `bright` brand story 110-120 · `drive` promo 126-140 · `doc` tension 85-95 · `essay` low pulse 85-95 · `air` product 100-125 · `house` 120-126.
A real track is better: `"music": {"file": "track.wav", "db": -12}`, set `bpm` to its tempo. Remind the user of the rights.

## Voice-over
Give it to a **sub-agent** (or do it as a separate step) with exactly this:
> You record the voice-over of a film. Text: `<text, one sentence per line, with the scene number>`. Language: `<..>`. Voice: `<female | male | either>`, tone: `<calm, quick, dry, warm>`.
> 1. List the voices **the user has** in their voice tool (their own and library voices). Choose three that fit language, sex and tone. Prefer conversational or narration voices, never "announcer".
> 2. Record sentence 1 with each. Listen for: breath, falling pitch at sentence ends, no equal stress on each word, names said correctly. Keep the most human one; tell me its name.
> 3. Record the whole text **in one take**, not sentence by sentence. Settings: stability middle to low, style low, speed 1.0. Write numbers and abbreviations as spoken words; commas for small breaths, a dash for a turn.
> 4. Wrong word or flat sentence: record the whole take again, at most four times. Never stretch or glue words.
> 5. Return one WAV, 48 kHz, peak -3 dB, no music, no silence at the start, and its length in seconds.

Then make the picture follow the voice:
```
python3 S/tools/voice.py time film recording.wav --lang en     # word times -> voice.json, places assets/sound/voice.wav
```
`"voice": {"at": 0.3, "db": 0}` in film.json; music to -18. **Set each `dur` from the word times**: a scene begins 0.1 s before its first word and lasts until the next one's first word. On-screen words are three to five of the spoken ones, not the sentence. About 2.6 words per second.
No voice tool: `voice.py say film "text" --voice af_heart` (free, offline; English, French, Spanish, Italian, Portuguese; Arabic online). It is decent, not human: tell the user.
