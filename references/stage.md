# Lit 3D sets: `ST`

A film as a place. Real After Effects 3D layers, lights, shadows, depth of field and one camera that glides through. Study `templates/hype/film.jsx`: it uses everything on this page.

## Space
Units are pixels. The floor is `y = 0`, **up is negative**, `z` grows away from the viewer. Put the whole film in one scene, `f.scene('One take', 0, END, function (s) {...})`. It starts at 0, so all times in it are film times (`T(i)` can be used directly). In a scene that starts later, times count from the start of the scene: use `s.at(T(i))`.
A room is about 3000 deep and 3600 wide. The camera works at `y` between -130 and -1900. Never let it reach `y >= -100`: it would go through the floor.

**How far away?** A camera with `zoom: 1500` in a 1080 wide film sees `0.72 x distance` px across. A word that is 1150 px wide fills three quarters of the frame from 2100 px away. So: `camera z = word z - 1.8 x word width`.

**Reading order.** Lines that stand one behind the other are read from the back (top of the picture) to the front (bottom). First words go to the back or on top, last words to the front.

## Build
```js
f.scene('One take', 0, 12, function (s) {
  var cam = ST.camera(s, { zoom: 1500, blur: 46 });                 // blur = how soft things outside the focus get
  ST.floor(s, '#ee4a22', { z: 800, w: 3600, h: 4400 });
  ST.gate(s, '#ee4a22', { z: 3000, w: 3600, h: 3200, dw: 1000, dh: 2300 });   // wall with an arched doorway; arch: false = square
  ST.plane(s, '#d13f1c', { x: -1800, y: -1600, z: 1500, w: 3000, h: 3200, ry: 90 });
  ST.lamp(s, 'spot', { from: [-1400,-2300,-1700], to: [80,-250,1000], power: 108, cone: 70, feather: 80, shadow: 62, soft: 46, color: '#fff0dc' });
  ST.lamp(s, 'ambient', { power: 34 });                             // without it shadows are black. Dark room 7-16, normal 34
  var w = ST.block(s, 'COPY', { font: 'tall', size: 610, x: 0, z: 1200, color: '#17100d', side: '#5a2a1c' });
  cam.shake(w.drop(0.6, 1500)[0], 20);                              // drop returns the time of the hit
  cam.fly([[0, { pos: [-620,-900,-350], at: [-80,-720,1200], roll: 5 }], [1.1, { pos: [160,-1000,-1050], at: [0,-400,1150], roll: -1 }, 0.55], [2.4, { pos: [60,-1500,1500], at: [0,-600,3700] }]]);
});
ST.finish(f.main, { bloom: 0.3, grain: 2 });
```

| call | makes |
|---|---|
| `ST.camera(s, {zoom, blur})` then `.fly(K)` `.shake(t, px)` `.breathe(px)` | the camera. `K = [[t, {pos, at, roll, zoom, focus, blur}, g], ...]`. `at` is what it looks at, `focus` the sharp point (normally `at`). `g`: 1 flies past, 0.55 lingers, 0 stops. Values not named carry over |
| `ST.floor`, `ST.plane`, `ST.gate` | surfaces. Name them `floor ..`, `wall ..`, `doorway ..` or leave the default names: the preview sorts by them |
| `ST.lamp(s, 'spot' \| 'point' \| 'parallel' \| 'ambient', {from, to, power, color, cone, feather, shadow, soft, on, off, how, keys})` | light. `on`/`off` = times, `how` = `clunk` (default) `flicker` `fade`. `from` may be a key list: the lamp moves |
| `ST.block(s, word, {font, size, color, side, depth, x, y, z, ry})` | thick word. `.drop(t, height, {tilt, dur})` `.topple(t, 84 or -86)` (away or towards us) `.swing(t, degrees, dur)` `.letters(style, {t, each, dur})` `.nul` (move this) |
| `ST.letters(text, 'flip' \| 'dive' \| 'tumble' \| 'door', {t, each, dur, out})` | one letter after the other, turning in space |
| `ST.paint(s, str, {z, font, size, color})` | words painted on the floor; `wall: true` on a wall |
| `ST.card(s, name, w, h, {x, y, z, ry}, function (c) { c.hold(layer, z, material) })` | an object of layers at different depths: photo print, speaker, ticket |
| `ST.beam`, `ST.motes`, `ST.puff` | visible light, dust in the air, dust from a hit |
| `ST.mat(layer, {casts, shadows, lights, ambient, diffuse, spec, shine})` | surface of any 3D layer. Neon: `{casts: 0, shadows: 0, lights: 0}` plus `fx('glow')` plus a red point lamp next to it |
| `ST.finish(f.main, {bloom, grain, vignette})` | the last pass over the whole film |

Every call takes `life: [t0, t1]`. **Use it**: a room that is not visible must be off, otherwise rendering gets slow. Two rooms at a time is right.

## Make it good
- **One physical event per room, and it means the sentence.** Falls, tips over, is switched on, is switched off, is flown through, gets pushed, pulls something along. Do not repeat one.
- **The camera is one curve.** Four kinds of place: low and close to the floor for something heavy, high and looking down for rows, from the side for thickness, straight for the calm end. Change between them.
- Give it time: a flight between rooms needs 0.5 to 0.8 s. Under 0.4 s it is a jerk. Start leaving on the last word.
- Doorway in the middle of the path: the point halfway between two rooms should be near `x` of the door and lower than its top.
- Lamp *behind* the camera and to one side (`z` 1300 to 1700 before the room), 2000 to 2300 high. A lamp straight above leaves the front of the letters dark.
- Shadow colour comes from the floor colour. Pure floors look best: vermilion, cobalt, yellow, green; white only for coloured light.
- Text side colour: the floor colour mixed into the text colour, darker.
- One heavy word per film gets the biggest fall, the dust, the `slam` and the strongest `shake` (30). Others 8 to 20.
- Sounds: falls `thud` `drop` `slam`, lamps `clunk` `switch`, flight `whoosh_long`, all on the frame where it happens.
- Black type: add `spec: 3` to the block, otherwise its shine makes it grey. A picture on a wall stands at least 60 px in front of it.
- A dark word needs light behind it, a white word a coloured or dark wall. Look at every rest frame.

Limits: up to about 100 visible layers at once and one shadow lamp per room (three only in a room with a single short text). A block is 6 to 12 layers. Such a set renders much slower than a flat scene, in the preview and in After Effects: tell the user.

**Looking at it.** Judge with `sheet` and `frame`; they take seconds. A moving test: `preview <film> --k 0.3 --fps 15`. The full preview of an 18 s set is slow (about an hour at `--k 0.67 --fps 30` on two cores), so start it in the background and only once the sheets are right. The final one needs `--fps 30`: soft motion needs all frames. Then step through it: a surface that covers the lens for one frame is easy to miss in a sheet.
