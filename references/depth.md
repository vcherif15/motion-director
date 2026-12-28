# Depth and elegance

A flat film is a film where every thing is on the same plane, arrives the same way, and stops. This is the
difference between a graphic that was animated and a piece that was *directed*. Apply all of it, on every film,
unless the chosen style says otherwise.

## 1. Three planes, always

Before the first keyframe, decide the depth of the scene and say it out loud in a comment:

```
// far: colour + light   mid: the subject   near: something that passes in front
```

| plane | what lives there | camera response |
|---|---|---|
| far | wall, sky, gradient, blur, a second image at 12% | moves 0.4 to 0.6x of the mid |
| mid | the thing the sentence is about | 1.0x |
| near | an edge, a hand, a card, type that occludes | 1.6 to 2.4x |

Give each plane its own null (`var far = s.nul(...)`, `mid`, `near`) and parent to it, then move the nulls, not
the layers. Parallax that comes from three nulls with different keyframes reads as space; a zoom on everything
reads as a screenshot.

`s.world([[t, {x, y, zoom, rot, ry, rz}], ...])` already drives the whole scene as one depth rig — pass a
different `push` per plane for the strongest effect (`references/engine.md`, Camera).

## 2. Light makes the planes believable

One scene, one key direction, one rim. In `film.jsx`:

- `s.vignette('#000000', 0.35 to 0.55)` on almost every scene: it pulls the eye to the centre and hides the flat edge.
- `s.grain(3 to 6)` once on the whole film (adjustment layer at the end), never per scene.
- A shadow needs a *caster*: `s.rect(...)` behind the object at 18 to 30% of its size, offset down and right, blurred.
- Type that must read gets thickness: a real drop shadow at 30%, or `outline` in the text options, or a card behind it.
- Glow only on the accent colour, and only where the sentence is about light, heat, or a screen.

## 3. Nothing stops dead

After an arrival, keep creeping: `[..., 'drift']` on the last key of the mid plane, 0.5 to 1.5% of the frame per
second. A layer that holds perfectly still for more than 1.2 s looks like a still image in the middle of a film.
`check` warns at 2.5 s; a director acts at 1.2.

## 4. Secondary motion is the elegance

Whatever arrives, swings after it:

- rotation lag: the object settles 3 to 8° past, then returns (`back` curve, 0.12 to 0.25 s).
- scale overshoot: 102 to 106% for 2 to 4 frames on a hit, 100% after.
- stack follow: 2 to 6 frames between the leader and the things behind it; more for the far plane (it is farther).
- the camera arrives *before* the eye needs to read, then lets the object overtake it.

## 5. Changes are carried, not cut

Between two scenes, one of these must be true: the camera passes through something; a colour grows until it is
the whole screen; an object from scene A becomes an object in scene B; a light sweep crosses (`MV.streak`). A hard
cut is allowed when the sound hits on it, and then the new frame must already be moving at 120%.

## 6. Atmosphere has to earn its place

`SKILL.md` rule 5 still holds: dust, bokeh, grain and light shafts stay only when the film is about film, night,
memory or weather. A drifting particle that means nothing is the surest mark of a generated film.

## 7. The last two seconds

Pull the near plane away, let the mid settle, and keep the far plane moving for 0.6 s after everything else stops.
That single asymmetric stop is what makes an ending feel authored.
