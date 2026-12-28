# Space: nothing touches, everything is measured

A generated film fails spatially long before it fails in colour: a word lands on another word, a block sits 3 px
from the edge, three gaps are three different numbers that were never chosen. The eye reads a frame as ink and
air; if the air is accidental, the film looks accidental.

`mo.py` measures it. Do not guess, and do not trust your eye on a 400-pixel preview:

```
python3 S/tools/mo.py layout myfilm              # the audit, same rules as inside check
python3 S/tools/mo.py layout myfilm --t 3.2      # writes an annotated frame: every box, every margin
```

`check` runs the audit on every pass. `ERROR` blocks `pack`.

## What is measured

| finding | level | the rule |
|---|---|---|
| letters collide | ERROR | two words of the same line overlap by more than 10% of the smaller one, for over 0.2 s |
| cut at the edge | ERROR | a reading block is touched by the frame edge while it rests |
| words collide | WARN | two reading blocks from two layers overlap, at the same depth, while both rest |
| two blocks almost touch | WARN | the gap between two headline blocks is between -2% and +5% of the short side |
| inside the unsafe edge | WARN | a resting block is closer than 3% to the side edge |
| in the caption band | WARN | portrait content resting in the bottom 7.5%, where the app draws its own buttons |
| off-centre by accident | WARN | 4 to 10% difference between the left and right margin: not centred, not pushed |
| no air | WARN | the blocks span more than 86% of the frame for over 0.6 s |

Things that are *not* judged: layers behind a mask or a track matte, things with an effect (they are mid
transition), text that bleeds past both side edges (a page shown close-up), a thing inside a prop (a poster, a
phone screen), and anything that is not at rest.

## The numbers to design with

- **Margins.** 5% of the width as the working margin; 8 to 12% when a scene is quiet; never 2 to 4%, which reads as
  a mistake. If you want edge tension, go to 0.5% and let the block be cut on one side only.
- **Gaps.** Pick one scale and use it: `s8 / s16 / s32 / s64` on a 1080-wide frame, or 0.4x / 0.8x / 1.6x the lead
  type size. A gap that is between two steps of your own scale is the usual "almost touching".
- **Stacks.** Lines of one thought share one leading (1.06 to 1.14 of the size). Between two thoughts, at least
  1.6x that. Three numbers in one column means there is no system.
- **Optical, not geometric.** A block of type is centred on its ink, not on its bounding advance: a right-aligned
  line and a centred line of the same text end at different pixels. Align to the ink edges.
- **Type size as space.** A 60 px line needs the same air above it as a 240 px line needs above *itself* — scale the
  whitespace with the type, or the frame tips over.
- **One resting frame per scene.** Every scene has at least one moment where nothing moves for 0.4 s. That is the
  frame you measure, and the frame `layout` judges. Animate into it, hold, then leave.

## Working with it

1. Write the scene. `layout myfilm --t <the resting second>`, open the PNG, look at the boxes.
2. Fix the geometry with *numbers from your scale*, not by nudging 3 px until the warning clears.
3. If a warning is a real choice (a deliberate bleed, a poster inside a poster), write the exception in `film.jsx`:
   `// ok: the page is shown close-up, it must bleed`. `check` then stays quiet about it.
4. Read the whole list before you render: four warnings spread over a film is four decisions you did not make.
