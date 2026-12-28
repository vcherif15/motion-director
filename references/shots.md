# All shots

Each example was built with the engine; `shots.jpg` shows them. Copy the entry, put in the words and pictures of your film.

![shots](shots.jpg)

## swarm
Noise, demand, too many messages; opens a film. 2 to 4 s. Needs `cards`; may have `plate bg from hero beat`.
```json
{"shot": "swarm", "plate": "props/desk.jpg", "from": [0.505, 0.5], "hero": 3, "cards": [{"name": "Lena", "text": "Where is the file?"}, {"name": "Tom", "text": "Which version?"}, {"name": "Omar", "text": "Who has access?"}, {"name": "Your whole team", "text": "Where is everything?"}], "dur": 2.9}
```
`plate` seen from above, `from` = point (share of the frame) the messages burst from, `hero` = index of the card the viewer reads. 4 to 12 cards, each text under 20 letters.

## press
The decision: one button, very close, clicked. 1.5 to 3 s. Needs `label`; may have `plate bg pill word at close`.
```json
{"shot": "press", "plate": "props/room.jpg", "pill": "props/pill.png", "label": "Tidy up", "word": "Tidy up", "letterbox": 0.13, "dur": 2.4}
```
One verb, two words at most. `word` = what the label becomes after the click. Follow it with `enter: "impact"`. Without `pill` the button is drawn.

## behind
One word behind one object: the calm answer. 1.8 to 3.5 s. Needs `word object`; may have `left right bg ink sub`.
```json
{"shot": "behind", "word": "Quiet", "object": "props/umbrella.png", "left": "one home", "right": "for the work", "bg": "fx/sky.jpg", "ink": "paper", "sub": "lead", "dur": 2.4}
```
`word` of 4 to 8 letters, the object covers its middle. Works with every upright object. `ink`, `sub` = colour roles.

## split
What you get: a panel rises, title, pictures, list. 2.4 to 5 s. Needs `title`; may have `list thumbs object bg`.
```json
{"shot": "split", "object": "props/umbrella.png", "bg": "fx/sky.jpg", "title": "One place for *all of it*", "thumbs": ["props/desk.jpg", "props/room.jpg", "fx/sky.jpg"], "list": ["Files and versions", "Notes", "Conversations"], "dur": 3.4}
```
Put it right after `behind` with the same `object` and `bg` and `enter: "cut"`: the object stays, the panel rises under it.

## unpack
Everything included: a folder opens. 2 to 3.5 s. Needs `word back front tabs`; may have `at bg`.
```json
{"shot": "unpack", "word": "together", "back": "props/folder_back.png", "front": "props/folder_front.png", "tabs": ["Files", "Notes", "Chats"], "dur": 2.4}
```
A container opens. `tabs` = 2 to 4 single words. Any object made of a back and a front picture in the same frame works: box, envelope, bag.

## app
The product itself: an interface with a pointer. 2.4 to 5 s. Needs `brand nav title tiles`; may have `pills pick bg`.
```json
{"shot": "app", "brand": "Nook", "nav": ["Home", "Projects", "Files"], "title": "Find it in *one search*", "tiles": ["props/desk.jpg", "Brief", "props/room.jpg", "Budget"], "pills": ["Files", "Notes", "Chats"], "pick": 1, "dur": 3.4}
```
`tiles` = pictures or single words, `pills` = choices, `pick` = index of the one the pointer clicks. For a real product use its real words and screenshots.

## leader
Two to five single words; one with ! in front runs through at giant size. 1.5 to 5 s. Needs `words`; may have `bg`.
```json
{"shot": "leader", "words": ["Open", "Find", "!Done"], "dur": 2.9}
```
Single words. `!` = runs through the frame at giant size. Best between two dense scenes. Not a sentence cut into pieces.

## end
The last picture. 2.4 to 5 s. Needs `name`; may have `line action mark big mono stroke bg hit ink`.
```json
{"shot": "end", "name": "Nook", "line": "Everything your team works on, in one place", "action": "Start free", "bg": "paper", "stroke": [[0.02, 0.85], [0.18, 0.2], [0.34, 0.5], [0.42, 0.85], [0.6, 0.6], [0.7, 0.15], [0.98, 0.8]], "dur": 3.4}
```
`mark` = the logo picture, or `stroke` = points (0 to 1) of a mark drawn in one line, or neither. `big: true` for an object instead of a logo, `mono: true` prints it black and white. Give it 2.4 s or more.

## prompt
Somebody asks, the machine works. 2.5 to 7 s. Needs `ask`; may have `hello steps bg`.
```json
{"shot": "prompt", "hello": "Good evening, Maya", "ask": "Payments fail every Sunday night. Find out why.", "steps": ["Read 214 files", "Found the locked job", "Wrote the fix and 6 tests"], "dur": 5.5}
```
Somebody types, sends, the work is done step by step. `steps` are results, not promises. Up to 4.

## statement
One sentence, big. 1.4 to 4 s. Needs `text`; may have `note object align bg beat ink size t by`.
```json
{"shot": "statement", "text": "Some bugs hide for *three years*", "note": "This one took an afternoon", "dur": 2.6}
```
3 to 9 words. `*word*` = accent, one per sentence. `object` = a cut-out beside it, `bg` = colour role to turn the mood.

## stat
One number and what it means. 2 to 4 s. Needs `value label`; may have `unit bars names hot from bg`.
```json
{"shot": "stat", "value": "99.98", "unit": "%", "label": "of Sunday payments now go through", "bars": [71, 74, 69, 76, 100], "names": ["1", "2", "3", "4", "Now"], "dur": 3}
```
Only true numbers from the brief. `from` = where counting starts, `hot` = index of the coloured bar. Leave `bars` out if you have no real series.

## collage
Paper cut-out with words on strips. 2 to 5 s. Needs `cutout text`; may have `tag side tone back ring ringColor bg mono size`.
```json
{"shot": "collage", "cutout": "gramophone.png", "text": "The machine did not play *music louder*", "tag": "It changed who got to hear it", "ring": [0.36, 0.3, 0.2], "side": "left", "tone": "lead", "ringColor": "accent", "dur": 4}
```
`ring` = [x, y, radius] inside the picture, where the pen draws a ring. `side` = where the cut-out stands. `back` = second cut-out behind.

## timeline
Two to five moments in time, the camera walks. 3 to 9 s. Needs `stops`; may have `bg line`.
```json
{"shot": "timeline", "stops": [{"when": "1877", "text": "Sound can be kept", "cutout": "gramophone.png"}, {"when": "1906", "text": "Sound can be made stronger", "cutout": "megaphone.png"}], "dur": 4}
```
Two to five stops, 1.5 to 2 s each. `when` can be a year, an hour, a price, a distance.

## cards
Two to four things of equal weight. 2.4 to 5 s. Needs `cards`; may have `title bg`.
```json
{"shot": "cards", "title": "It works the way you do", "cards": [{"title": "Reads first", "text": "The whole project, before one line is changed"}, {"title": "Shows its work", "text": "Every step can be opened", "hot": true}, {"title": "Knows when to ask", "text": "A question costs less than a wrong guess"}], "dur": 3.4}
```
2 to 4 things of equal weight; `hot` marks one, `image` puts a picture on a card. Once per film at most: cards are the shot nearest to a slide.

## code
Code that writes itself. 2.4 to 5 s. Needs `file lines`; may have `title hot light bg`.
```json
{"shot": "code", "file": "ledger/settle.py", "title": "Three lines, *one* cause", "lines": ["def settle(batch):", "    rows = open_rows(batch)", "-   with ledger.lock():", "-       write(rows)", "+   for part in chunks(rows, 500):", "+       write(part)"], "hot": 4, "dur": 3.6}
```
`+` and `-` in front mark added and removed lines, `hot` = index of the line that lights up. Real code only, 4 to 9 lines.

## picture
A photograph full frame, words on it. 1.4 to 4 s. Needs `image`; may have `text focus mono`.
```json
{"shot": "picture", "image": "fx/sky.jpg", "text": "Then the wind *turned*", "dur": 2.4}
```
A full-frame photograph or a clip (mp4). `focus` = [x, y] the lens comes from, `mono: true` prints it black and white.

## compare
Before and after. 2.2 to 4.5 s. Needs `left right`; may have `leftImage rightImage`.
```json
{"shot": "compare", "left": "Dry shoes", "right": "Wet shoes", "dur": 3}
```
A line runs across the frame. With `leftImage` and `rightImage` take the same subject from the same angle.

## Every shot also takes
| key | does |
|---|---|
| `dur` | seconds; snaps to half beats when `bpm` is set |
| `enter` | how this scene comes: `cut zoom impact push page iris tear settle` (`references/thinking.md`, 6) |
| `dir` | for `push`: left right up down |
| `at` | for `iris`: [x, y] where the shape opens. (In `press` and `unpack`: the second of the click or the opening) |
| `color` | for `tear`: colour of the torn sheet |
| `letterbox` | film bars, share of the height: 0.08 to 0.13. They glide between scenes |
| `micro` | one small true line in a corner (a source, a place) |

## Top of film.json
```json
{ "name": "Rain", "w": 1080, "h": 1920, "fps": 24, "bpm": 120, "world": "terra",
  "music": {"style": "air", "db": -13}, "voice": {"at": 0.3, "db": 0},
  "lead": "props/pointer.png", "teaser": 3.4, "ok": ["part of a warning you decided to accept"],
  "scenes": [ ... ] }
```
All pictures compose themselves for landscape, square and portrait. Check each format with `sheet`: long words may need shorter ones in portrait.

No shot fits? Write one: `references/fresh.md`, "Your own shot".