# Cloning a real video into an editable AE project

The user sends a film he likes and wants it as a project he can edit. You are not tracing a picture: you are
separating what moves from what is behind it, so that in After Effects every card, icon, cursor, headline and
magnifier is its own layer over a clean plate.

The proof is one number: **plate + alpha-weighted layers must equal the source frame, per pixel, for every frame of
the shot.** If it is not zero, the matte is wrong, not the test.

## The order

1. **Find the shots.** Decode sequentially (`cap.set(CAP_PROP_POS_FRAMES, n)` lies near the end of a file). Measure
   frame difference; a cut is a jump, not a threshold you tune per video. One shot = one comp.
2. **Pick the layers inside a shot.** Ask: what moves, and what only changes brightness? A static headline that
   never moves stays in the plate — that is lossless and one layer cheaper. 3 to 5 layers per shot is normal.
3. **Cut them out.** The matte is the hard part, and the wrong kind of matte is invisible until it renders:
   - UI art on a dark plate: **colour dominance only** (`clone.colour_matte`), never a brightness term — the plate's
     own highlights are brighter than the artwork.
   - Ink on light: connected components of `gray < threshold`, then a fixed zone per object.
   - A tracked object (magnifier, hand): seeded Hough circles or an object tracker, with a window that excludes the
     rest of the frame; smooth over 5 taps.
   - Keep the alpha **binary**. A soft edge that was never measured becomes a translucent band in the edit.
4. **Paint the plate.** Remove the artwork with `clone.poly_fill` (robust low-order sweep per row). Do not use
   `cv2.inpaint` — it leaves blotches that look like a watermark. In *one* pass per frame, and only where a layer
   will sit: the painted region is exactly the union of the layer alphas.
5. **Write the sequences.** `clone.write_sequences(dir, name, frames, masks, roi)` — one folder per layer,
   `name_000.png`, plus `sequence.json` with `roi`, `width`, `height`, `frames`. Each layer has a **fixed** ROI for
   the whole shot, so the glow has to be inside the alpha; a moving thing rides in its layer, it is not keyframed.
6. **Write `film.jsx`.** One comp per shot at the native size, nested in the delivery comp:

   ```js
   var shotComp = s.precomp("Aralam native", 740, 1260, {x: 540, y: 960, dur: 1.4, scale: 135}, function (c) {
     var bg = c.image("ae/aralam/background/background_000.png", {seq: true, x: 370, y: 630, w: 740, name: "background"});
     var card = c.image("ae/aralam/top_card/top_card_000.png", {seq: true, x: 369.5, y: 213.5, w: 313, h: 227, name: "top_card"});
   });
   ```
   `x, y` are the ROI centre; `w, h` are the ROI size; `{seq: true}` makes it a 20- to 60-frame footage asset the
   user can scrub. `bg.mb(false)` everywhere: motion blur on a plate of stills is a smear.
7. **Verify.** `python3 S/tools/clone.py verify assets/ae/aralam --ref ref/aralam.mp4 --start 145`. Three numbers
   must be printed: composite max channel error **0**, plate pixels changed outside the alpha **0**, partially
   transparent pixels **0** (unless the source really is translucent).
8. **Render and compare.** `mo.py check <film>`, then render every frame of every native comp through the stand-in
   and diff against the source frames: `FULL SWEEP EXACT` or it is not finished. Then `pack`.

## The traps that cost a day each

- **The film folder holds its own copy of the assets.** The renderer reads `<film>/assets/...`, so a stale copy
  renders the *previous* matte at the previous size and the numbers go wrong with nothing to show for it. Run
  `clone.py mirror <film> <assets/ae>` after every regeneration; it refuses when a PNG size disagrees with
  `sequence.json`.
- **Never verify with a boolean paste.** `region[m > 0] = src[m > 0]` passes a matte full of grey values that
  renders as a 17%-opacity band. Weight by alpha: `src * (m/255) + plate * (1 - m/255)`. That single line is the
  difference between a project that packs and one that lies.
- **One combined report is not refreshed by a single-shot run.** Regenerate the whole metadata file before trusting
  a probe, or the film is built from yesterday's ROIs.
- **Saturated artwork cannot be recovered by unpremultiplying.** If the source is a bright object on a same-hue
  plate, graded alpha cannot be solved: use binary components and let the alpha be exact.
- **A displacement test beats a diff.** Paste the layer somewhere else over the plate: if the plate shows artwork
  where the layer used to be, the paint-out failed, and a whole-frame MAE will not tell you.
- **`ffprobe` may be missing**; read `cv2.CAP_PROP_*` and decode instead. `np.nonzero` on an empty track raises.

## When the clone is not the job

If the user wants a film *like* the reference rather than *the* reference rebuilt, do not clone: take the world from
`references/fresh.md` and build new. Say which one you are doing before you
start — they have opposite definitions of success.
