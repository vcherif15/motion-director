# After Effects tools, seen from the script

## Which tool gives which look

| you see in good work | by hand in After Effects | here |
|---|---|---|
| fast start, long settle | Graph Editor, speed curve, influence 80-100% on the last key | curve `out` |
| words that blur and rise in | Text > Animate > Position, Opacity, Blur + Range Selector offset, Ease High/Low | `reveal` |
| text in time with a voice | Range Selector in Index units, one key per word | `reveal({times})`, `MV.say` |
| a line that draws itself | Trim Paths, End 0 to 100 | `draw` |
| shape turns into another | Path keys on a shape with equal point count | `morph` + `MG.form` |
| picture opens inside a word or slot | Track Matte (alpha) | `matte` |
| wipe with soft or round edge | Mask Path + Feather | `mask`, `maskShape`, `enter('wipe')` |
| camera glides over a layout | parent null with Anchor Point, Scale, Rotation | `s.world` |
| layout in depth | 3D layers, one-node camera on a null, Depth of Field | `s.camera` |
| text on a wave or circle | Path Options > Path + First Margin | `onPath` |
| smear on a whip | Directional Blur, composition Motion Blur 200 degrees | `fx('dirblur')`, on by default |
| neon | stroke + blurred copy in Add mode, or Glow | `MV.pill`, `glow` |
| collage | cut-outs, Drop Shadow, Tint, hold keys on 12s or 8s | `shadow`, `fx('tint')`, `MV.hand` |
| rough printed edge, heat, water | Roughen Edges, Turbulent Displace with moving evolution | `fx('rough')`, `fx('turbulent')` |
| film look | adjustment layer: Noise, vignette, light Tint | `grain`, `vignette` |
| macro photo | adjustment layer with Gaussian Blur and inverted mask | `MV.tilt` |
| the same thing many times | precomp used again | `precomp` + `again` |
| lively but not random | expression with two sines | `float`, `expr` |
| rolling numbers | tall text layer behind a precomp edge | `MV.digits` |
| real 3D object | pre-rendered sequence with alpha | `solid3d.py` + `image({seq:true})` |

## The tools that give depth (all in `ST`, see `stage.md`)

| you see in good work | in After Effects | here |
|---|---|---|
| words standing on a floor with a shadow | 3D layers, Spot Light with Casts Shadows, Material Options | `ST.floor`, `ST.lamp`, `ST.block` |
| thick letters | stacked 3D copies, darker towards the back | `ST.block` (native text, stays editable) |
| letters that turn or fly in space | Per-character 3D, animator Rotation X/Y and Position Z | `ST.letters`, `block.letters` |
| the lens is sharp on one word only | two-node camera, Depth of Field, focus on a null | `ST.camera`, `focus` |
| one long soft camera move | speed graph without a stop at any key, curved motion path | `cam.fly`, `MG.flow` |
| lamp bangs on, flickers | hold keys on Light Intensity | `on`, `off`, `how` |
| light you can see in the air | masked solid with Gradient Ramp, Add mode | `ST.beam`, `ST.motes` |
| weight | squash of speed, bounce, camera shake, dust on the hit | `drop`, `topple`, `cam.shake`, `ST.puff` |
| the picture looks filmed | Glow, Levels, vignette, Noise on adjustment layers | `ST.finish` |

The renderer is set to Classic 3D, so it looks the same in all versions from 2020. Do not switch a set to Advanced 3D or Cinema 4D: stacked type, shadows and focus change there.

## Script traps (all are caught by `check`)

- **Match names only**: `layer.property('ADBE Transform Group').property('ADBE Position')`. Display names are different in a French or Arabic After Effects.
- `setValue` on a property that has keys throws. Use one `anim` with all keys.
- Adding an item to an indexed group (effects, masks, shape contents, animators) makes earlier references invalid. Fetch the property again after `addProperty`.
- `layer.parent = x` recalculates the position. Use `setParentWithJump`.
- Keys on separate or spatial properties: `setTemporalEaseAtKey` needs one ease for spatial position, one per dimension for scale. `MG.keys` does it.
- Straight moves need spatial tangents set to zero, or After Effects curves the path by itself. `MG.keys` does it.
- After Effects cannot import SVG or WebP. Use `svg.py`; convert WebP to PNG.
- Fonts are chosen by PostScript name (`InterTight-Bold`), not by family name.
- Expressions: JavaScript, no display names, always return the right number of values. An error in an expression does not stop the script, so test it.
- No dialogs, no `executeCommand`, no render started by the script. File paths come from the script's own folder.
- `app.beginUndoGroup` once. The engine does it.

## The two traps that cost the most time

- **Times inside a scene are scene times.** `f.scene('X', 2.4, 4.8, function (s) { ... })` restarts the clock at 0 for
  everything written inside: an `anim` or an `MV.*` given a *film* time animates the layer after the scene is gone, and
  the frame you look at is a still colour field with nothing wrong in the code. Convert with `s.at(filmTime)`. `check`
  only sees it as "nothing moves at ..." - if that warning lands in the middle of a scene, suspect this first.
- **An entrance and an `anim` on the same property at the same second.** Both write a key at that instant, the interval
  becomes zero and AE throws `KeyframeEase speed is not a number`. The engine now clamps the interval to one frame, but
  the *look* is still wrong: start the drift after the entrance ends (`s.at(t) + dur`), or the object jumps.

## Rendering for the user
The film is already in the Render Queue with an H.264 template when that version has one (After Effects 2023 and newer). In older versions it uses the default output module; the user can also choose Composition > Add to Adobe Media Encoder Queue.
