# A fresh style

Use this when the user asks for "fresh", names a style you have no world for, or sends a link. You do not copy a film. You find out **why it feels that way**, write it down as numbers, and make your own with the same engine.

## 1. Get a reference
- The user's link or file. A Drive link must be shared with "anyone with the link"; if not, ask.
- Only a style name ("Vox", "Swiss", "Y2K"): search for three good films in that style, choose the one that fits the subject, tell the user which.
- A site refuses the download: ask the user for the file, or work from screenshots you can see. Never pretend to have seen a film.

## 2. Measure
```
python3 S/tools/study.py reference.mp4 study/        # a video, a link, or a folder of frames
```
Gives `report.md` (rhythm, how struck or calm the moves are, zoom and turn per shot, kinds of change, colours), `overview.jpg`, `shot_NN.jpg`, `cut_NN.jpg` (every frame around every change) and a draft `world.json`.

## 3. Look, and fill this sheet
Numbers say *when*. Only your eyes say *why*. Open **all** pictures.
```
WORLD      where are we (desk, paper, void, room)? one light from where? what material is everything made of?
COLOUR     ground / main / accent / the colour used once. Which one is never used for text?
TYPE       family feeling, weight, how big against the frame, upper or lower case, where does it stand
OBJECTS    what kind (cut-out photo, 3D, line, screen)? how do they enter: thrown, laid, dealt, drawn?
CAMERA     strikes or glides? does it turn? what is close to the lens?
MOVES      on every frame, or on every 2nd or 3rd (paper, stop motion)?
CHANGES    for each cut_NN.jpg: what carries over? how many frames? what is on the frame of the cut itself?
TEXTURE    grain, print dots, paper, blur, edges
SOUND      materials you hear; where is silence
SIGNATURE  the 3 to 5 things without which it would be another style
NOT        what this style never does
```
The signature list is the result. Each entry becomes a line of your world or a shot of your own.

## 4. Your world
Put it into `film.json` as `"world": { ... }`. Start from the draft, or from a base and change what differs:
```json
"world": {
 "base": "vox",
 "fonts": { "head": "Anton:400", "text": "Archivo:600" },
 "color": { "bg": "#f3f0e8", "paper": "#ffffff", "ink": "#111111", "accent": "#e4002b", "accent2": "#1f4fd8", "lead": "#e4002b", "soft": "#d8d2c4", "shade": "#111111" },
 "type": { "reveal": "mask", "track": -30, "lead": 0.92 },
 "camera": { "style": "strike", "zoom": 0.2, "rot": 0, "drift": 0.015, "beat": 0.6, "settle": 0.5 },
 "finish": { "halftone": 0, "leak": 0, "dust": 0, "vignette": 0, "grain": 4, "shadow": 0.2 },
 "enter": "push"
}
```
| key | meaning |
|---|---|
| color | roles: `bg` ground, `paper` light surface, `ink` text, `accent` the loud one, `accent2` second, `lead` third, `soft` quiet tint, `shade` shadows (a dark of the main hue, never black) |
| type.reveal | `cool` letters come hot and cool down · `mask` out of an edge · `stamp` printed · `soft` settle · `type` typed |
| camera.style | `strike` first frame does most of the move · `calm` long soft arrival |
| finish | halftone 0-1, leak 0-1 (sunlight), dust 0-30, vignette 0-60, grain 0-8, shadow 0-1, paper: a texture picture |
| lead | a cut-out that travels through the film (`props/pointer.png`), or leave it out |
Fonts: any Google font `Family:weight`, or a file in `fonts/`.

## 5. Your own shot
Every fresh style needs one to three shots no other film has: the signature. Write `shots.jsx` next to `film.json`:
```js
/* a ruler of words: the camera runs down a giant list and stops on one */
DR.shots.index = function (s, q, d, D) {            // s scene, q this entry of film.json, d seconds, D the director
  var n = q.items.length, row = D.H * 0.24, i, k, K = [[0, { y: -row * 1.5, zoom: 1.1 }]];
  for (i = 0; i <= q.stop; i++) K.push([0.35 + i * 0.28, { y: row * i }, D.HIT]);      // one strike for each line
  K.push([d + 0.6, { y: row * (q.stop + 0.06), zoom: 1.04 }, 'drift']);                  // and never quite still
  var cam = D.rig(s, K);                                                                 // cam.far, cam.mid, cam.near: three planes
  D.ground(s, q, cam);
  for (i = 0; i < n; i++) {
    k = D.type(s, q.items[i], [D.W * 0.08, D.H * 0.5 - row / 2 + i * row, D.W * 0.84, row * 0.8], { size: 220, lines: 1, color: i === q.stop ? 'accent' : 'ink', parent: cam.mid });
    if (i === 0) D.say(k, 0.02);
    D.cue('tick', 0.35 + i * 0.28, -14);
  }
  D.lead(0, { off: 1 });                                                                 // the travelling object leaves
};
```
and use it: `{ "shot": "index", "dur": 3, "items": ["Rain", "Wind", "Sun"], "stop": 2 }`. `check` tests it like the built-in ones.

What `D` gives you (sizes in pixels of the frame; `D.px(20)` = 20 px on a 1080 short side):
| call | does |
|---|---|
| `D.W D.H D.tall` | frame; `tall` is true for portrait. Compose both |
| `D.box(x,y,w,h)` | shares of the frame to pixels |
| `D.cam(s, d, {from:{zoom,rot,x,y}, settle, beats:[[t,{zoom,rot}]], drift})` | the usual camera: arrives, strikes on beats, creeps. Returns three planes |
| `D.rig(s, [[t, {x,y,zoom,rot}, curve], ...])` | your own path for the three planes |
| `D.ground(s, q, cam)` | the ground: `q.bg` = a colour role or a picture |
| `D.type(s, words, [x,y,w,h], {size, role, lines, align, v, color, on, parent})` | sets words as large as the box allows, breaks lines evenly, keeps contrast. `*word*` = accent |
| `D.say(text, t, {how, by})` | lets the words arrive in the way of this world |
| `D.prop(s, file, {w or h, x, y, parent, shadow, rot})` | a cut-out with a coloured shadow |
| `D.alive(layer)` `D.hand(layer, degrees, d)` | breathes; moves by hand on 8s |
| `D.pop(layer, t)` `D.fly(layer, t, from, to, dur)` | lands; travels |
| `D.chip(s, word, x, y)` `D.tile(...)` `D.strips(...)` | pill; picture tile; words on printed strips |
| `D.even(s, list, w, h, {role, size})` | one type size for all lines of a list |
| `D.cue(sound, t, db)` | a recorded sound; the loudest moment lands on t |
| `D.lead(t, {x, y, w, rot})` | where the travelling object is, in shares of the frame |
| `D.HIT D.SOFT D.WIND D.WHIP` | measured curves: strike and settle, soft arrival, wind up, whip |
Everything else of `references/engine.md` works on `s` too: `s.image s.rect s.path s.svg`, `layer.anim layer.fx layer.maskShape`. The script is ES3: `var`, `function`, no arrows, no `let`.
Your own change of scene: `DR.changes.name = function (X, a, b, m, o) { ... return seconds; }`, X = the moment, a leaves, b comes, m = main composition.

## 6. Prove it
Put three stills of the reference next to three of yours (`mo.py frame`). Go through the signature list line by line. Something missing? That is the next thing to fix, not more scenes. Never use the reference's own words, logo, characters or footage.
