# Engine: every call for hand-written scenes

Most films need only `film.json` (`shots.md`). Use these calls inside your own shots (`shots.jsx`, `fresh.md`) or for a whole film written by hand (`film.jsx`, as in `ribbon`, `archive`, `hype`).

`film.jsx` is ExtendScript (ES3): `var`, `for`, `function`. No `let`, arrow functions, template strings, `map`/`forEach`, nested `?:` without parentheses, or mixed `&&` / `||` without parentheses. The check says which line.
Times are seconds. In a scene they count from the start of the scene; `s.at(filmTime)` converts. Positions are pixels in the scene. Colours are `'#rrggbb'`.

**Key lists** are the heart: `[[time, value, curve], [time, value, curve], ...]`. The curve describes the move *into* that key.

| curve | use |
|---|---|
| `out` / `outSoft` | arriving |
| `io` (default) / `ioSoft` | from A to B |
| `in` | leaving |
| `whip` | very fast middle: change of scene |
| `back` | passes the target a little, returns |
| `drift` | slow creep only |
| `hold` | jumps at that time |
| `[x1,y1,x2,y2]` | your own, as cubic-bezier |

## Film
```js
var f = MG.film({ name, w, h, fps, dur, bg, fonts: { main: 'PostScript-Name', serif: '...' } });
f.scene('Name', t0, t1, function (s) { ... });     // later scenes lie on top: overlap 0.05-0.3 s for a transition
f.music('music.wav', -13);  f.sfx('hit', time, -8);   // the loudest moment of the effect lands on time
f.voice(0.3);               // place voice.wav; from now on MG.said / MG.saidWords give film times
f.sound('file.wav', t, db, { fade: 1, fadeIn: 0.5 });
f.main                      // the top composition as a scene: for things that run through several scenes
f.done();                   // last line, always
```
`MG.said('word', nth)` = film time of a word. `MG.saidWords(first, last)` = list of times, words counted from 0.

## Things in a scene
Common options: `x, y` (default centre), `z`, `rot`, `scale`, `op`, `parent`, `blend`, `name`, `in`, `out`, `flat` (stay 2D in a 3D scene).

| call | makes |
|---|---|
| `s.bg('#hex')`, `s.bg({a, b, angle})`, `s.bg({a, b, radial:true, x, y, size})` | background |
| `s.text(str, {font, size, color, max, wrap, align, track, lead, outline, ay:'base'})` | text. `max` shrinks to a width. `\n` = new line. `.w` = real width |
| `s.image('file.png', {w \| h \| cover:[w,h]})` | picture or video from `assets/`; `{seq:true}` for a numbered image sequence (loops) |
| `s.svg('name', {w, fill, stroke, sw})` | icon added with `svg.py`, as shape layer |
| `s.rect(w, h, {r, fill, stroke, sw})`, `s.oval(w, h, {...})`, `s.path(shape, {...})`, `s.line(points, {stroke, sw, smooth, cap})` | shapes |
| `s.shape({..}).add({rect:[w,h,r], at:[x,y]}, {fill}).add(...)` | several shapes in one layer |
| `s.nul(x, y)` | control null, use as `parent` |
| `s.precomp('Name', w, h, {x, y, ...}, function (c) {...})` | composition inside the scene; `s.again(pre, {...})` uses it once more |
| `s.solid(color, {w, h})`, `s.adjust('name')`, `s.grain(4)`, `s.vignette(color, strength)` | solids, adjustment layer, film grain, dark edges |

New things lie on top. Order: `.above(other)`, `.below(other)`.
Shapes for `path`: `MG.poly(points, closed, smooth)`, `MG.rrect(x,y,w,h,r)`, `MG.ellipseShape(cx,cy,rx,ry)`, `MG.arcShape(cx,cy,r,deg0,deg1)`, `MG.form('circle|flower|blob|star|square|capsule', r, {w,h,petals,seed,turn})`. All `MG.form` shapes morph into each other.

## Moving things
```js
l.anim('pos', [[0,[540,1200]], [0.7,[540,960],'out'], [3,[540,930],'drift']]);   // pos scale rot op anchor rx ry
l.anim('pos', K, { curve: 1 });          // rounds the corners of a path through 3+ points
MG.arc(l.tr('pos'), t0, [x,y], t1, [x,y], 0.3, 'io');      // flight in an arc
l.shape('size', K, n)                    // size round path start end offset stroke width fill fop | gpos gscale grot gop, n = shape group
l.draw(t, dur); l.undraw(t, dur);        // trim paths: line draws on, runs out
l.morph([[0, shapeA], [0.6, shapeB, 'io']]);
l.enter(kind, t, dur, {d, from, ease, side});  // fade rise drop left right pop zoom blur wipe
l.leave(kind, t, dur, {d, to});                // fade rise drop left right pop zoom blur
l.life(t0, t1);  l.float(ax, ay, period);  l.spin(degPerSec);  l.along();  l.expr('rot', 'value+Math.sin(time)*4');
```

## Text
```js
t.reveal({ by:'char|word|line', style:'riseblur', t:0, each:0.08, dur:0.5 });   // styles: fade blur rise riseblur drop up scale side wide type
t.reveal({ times:[0.2,0.5,0.9], style:'blur', dur:0.3 });     // one time per word
t.reveal({ by:'line', style:'up', clip:true });               // out of an invisible edge
t.hide({ by:'word', style:'rise', t:2, each:0.04 });
t.tone('#ff4b1f', [2, 3], 1.2);                               // colours the third word at 1.2 s; [0, 2] = the first two
t.words([[0,'one'],[0.5,'two']]);                             // text changes at once
t.onPath(shape, margin);  t.box();  t.center();
```

## Look
```js
l.blur(20) or l.blur([[0,40],[0.5,0,'out']]);  l.glow(60, 1.2, 90);  l.shadow({distance, soft, opacity, angle, color});
l.ramp('#a', '#b', 90);          // gradient on text or shape
l.matte(other);  l.matte(other, true);      // visible only inside / outside other
l.mask(x, y, w, h, {r, feather});  l.maskShape(shape, {feather, keys});
l.fx('dirblur', {angle, amount});   // also: shadow fill ramp tint choke glow noise turbulent rough slider lensblur zoomblur radialblur sweep bevel lens tile move levels fractal. The preview cannot draw zoomblur, radialblur, sweep, bevel, lens, tile, move and fractal; they exist only in After Effects and `check` names them. Do not let a scene depend on them. Values may be key lists
l.mb(false);                        // motion blur is on for everything; switch it off on very large slow things
```

## Camera
**Flat** (most scenes). Make it first, then `parent: w` on everything that belongs to the world:
```js
var w = s.world([[0, {x:540, y:960, zoom:1.2, rot:-4}], [0.8, {zoom:1, rot:0}, 'out'], [2.4, {zoom:1.04}, 'drift'], [2.55, {zoom:2.6}, 'in']]);
```
`x, y` = the point that sits in the middle of the frame. Values not named carry over. Things without parent stay fixed to the lens.

**3D**, for depth, tilt and focus. Everything made after it is 3D:
```js
var cam = s.camera();  cam.move([[0, {x, y, z, push, rx, ry, rz}], [1, {...}, 'out']]);   // push = px closer. x,y,z = point looked at
cam.focus([[0, 0], [1, 400, 'io']], 80);  cam.handheld(6);
```

**A lit 3D set** with floor, lamps, shadows, thick type and one flowing camera: `ST`, see `stage.md`. This is the way to real depth.

**One soft move through many points**, for any property: `MG.flow(l.tr('pos'), [[0,[540,1500]], [1,[300,900], 0.6], [2.4,[540,960]]])`. The speed never drops to zero on the way. Third value: 1 passes, 0.5 lingers, 0 stops.

## Ready moves (MV)
Copy the example from the template named; open its `film.jsx` for the full scene.

| move | does | template |
|---|---|---|
| `MV.say(s, str, firstWord, {text options, style, dur})` | words appear when they are spoken | - |
| `MV.ribbon(s, {words, colors, inks, h, size, times, pull, pullDur})` | camera rides a thick band with words, pulls back | ribbon |
| `MV.blocks(s, {x, w, y, h, colors, t, steps, each, heights})` | colour blocks that step and grow | ribbon |
| `MV.digits(s, {from, to, t, dur, size, color, x, y, turns})` | rolling number | archive |
| `MV.echo(s, {x, y, r, to, t, n, color, sw})` | rings leave a point | - |
| `MV.marker(s, {x, y, w, h, t, color})` | highlighter over words | - |
| `MV.streak(s, t)`, `MV.tilt(s, {ry, amount})` | light before a hard change; macro focus band | - |
| `MV.select(s, {x, y, w, h, t, color})` | editor selection closes on a word | archive |
| `MV.torn(s, str, {text options, tilt, paper})` | words on torn paper, returns `{paper, text}` | archive |
| `MV.waves(s, {x, y, a0, a1, r0, r1, n, color, t, end})` | thick signal bands | archive |
| `MV.hand(layer, degrees, t0, t1)`, `MV.punch(s, world, [[t, zoom], ...])` | stop motion; jump cuts closer | archive |
| `MV.phone(s, {w, x, y, rot}, function (c) {...})` | phone, screen is 620x1360 | - |
| `MV.pill(s, {w, h, color, text \| icon, x, y, fill})` | neon capsule | - |
| `MV.slam(s, {font, size, y:[...], words:[[text, t, color, size], ...]})`, `MV.shock(world, t, px)` | words drop on beats; short shake | - |
| `MV.leader(f.main, [[t, {x, y, form, r, color, glow}, curve], ...])` | one shape that leads the film | - |
| `MV.wake(s, str, {text options, times or t, hot})` | letters light up, then cool down | - |
| `MV.ring`, `MV.box`, `MV.ghosts` | soft light ring; design-tool frame; echo column | - |
| `MV.mesh(s, base, [[x, y, r, color, dx, dy], ...])` | drifting colour clouds | - |
| `MV.cursor(s, [[t, {x, y, rot}, curve], ...], {clicks:[t], size, parent})` | pointer that acts | - |
| `MV.rainbow(s, {x, y, W:[[t,[w,h]],...], P, r, sw, fill})` | capsule with turning spectrum edge | - |
| `MV.confetti(s, {x, y, t, n, spread, fall, dur, colors, size})` | paper burst | - |

A new move: write it as a function in `film.jsx`. It may use every After Effects property through `l.layer`, `l.tr('pos')`, `l.layer.property('ADBE ...')`, with `MG.keys(property, K)` for movement. Read `ae-tools.md` for the traps.
