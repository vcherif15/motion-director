# Pictures

A film with four excellent pictures beats one with fifteen average ones. Order: the user's own material, then your image tool, then the library, then type alone.

## With your image tool
Write **one look line** first and end every request with it, so that all pictures share one light:
> `Look: soft studio light from upper left, pink rim light from behind right, matte plastic with a clear coat, colours violet #7d4df0, pink #e765cf, magenta #ef1576, 85 mm lens, no text.`

| you need | ask for | then |
|---|---|---|
| an object to put into the film | `one <object>, whole object visible, centred, nothing cut off, on a flat plain green background, no shadow on the ground, no text. Look: ...` 1500 px | `tools/cutout.py raw.png film/assets/x.png --check c.png` and open `c.png` |
| a ground (`plate`, `bg`) | `<place>, seen from straight above / from the front, room on every side, empty centre` in the shape of the film, 2500 px wide | as it is; keep it calm behind words |
| a paper cut-out (vox) | `black and white press photograph of <object or anonymous person>, 1920s, hard flash, plain light grey background` | cutout.py; the shot makes it black and white |
| the same object from another side | the first picture as reference + `same object, same light, seen from ...` | cutout.py |
| a screen | build it: the shots `app`, `prompt`, `code` draw it as real layers. The user's screenshot is better than any invented one | crop, 2 px sharper than needed |

Green for people, metal, white things; magenta ground for green things. Look at each picture at full size before using it: wrong letters, sixth finger, melted edge, second light = make it again.
`cutout.py`: pale parts gone, lower `--tol`; a halo, raise it; closed areas still filled, `--holes`. Transparent PNGs from your tool can go in directly.
Crop with intent: cut in at the point that tells the story, not in the middle. `focus` in `picture` says where the eye goes.
Nobody famous, no real person in a place they never were, no logo of a company the film is not about.

## Without an image tool
- `library/props/`: `cursor pill folder_back folder_front umbrella headphones marker mug` (cut-outs), `desk room` (grounds), `cursor_seq` (turning), `pointer`. All in the light of `wave`.
- Blender installed: `blender -b -P S/tools/props.py -- out all --pal my.json` renders the same set in your colours. New objects: write a function `P_name` there, `studio()` gives the shared light.
- `python3 S/tools/solid3d.py film logo=logo.svg --style block --material gloss --color '#ff3b1f' --move sway`: a logo, letter or icon as a turning 3D object.
- `python3 S/tools/svg.py add film cart=lucide:shopping-cart`: icons as shape layers (`lucide tabler phosphor phosphor-fill`; `simple:` for brand logos). One set per film.
- `python3 S/tools/textures.py`: makes light leak, print dots, paper, torn edge, sky again in other colours.

## Naming
Your files go to `film/assets/`, in film.json you write only the name: `"object": "lamp.png"`. Library files are written with their folder: `"props/umbrella.png"`, `"fx/sky.jpg"`; they are copied in by themselves.
