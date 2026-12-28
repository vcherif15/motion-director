#!/usr/bin/env python3
"""Remove the background of a generated or photographed object, with clean edges.

  cutout.py in.png out.png [--holes] [--tol 14] [--check check.png]

Method: the object was generated on ONE flat colour. The colour is sampled from the border, keyed in
Lab, soft edges get a true alpha and the background colour is subtracted from them (no halo).
--holes also opens enclosed areas (cup handles, arches). --check writes the result over dark, light and
saturated grounds at once: LOOK at it for halos and missing parts.
If the picture has a real background and `rembg` is installed, it is used instead (--rembg).
"""
import sys
import numpy as np, cv2
from PIL import Image


def cut(img, tol=14, holes=False):
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255; h, w = a.shape[:2]; lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB)
    b = max(4, min(h, w) // 60); edge = np.zeros((h, w), bool); edge[:b] = edge[-b:] = True; edge[:, :b] = edge[:, -b:] = True
    key = np.median(lab[edge], 0); spread = np.percentile(np.linalg.norm(lab[edge] - key, axis=-1), 90)
    if spread > 22: print(f"!! border is not one flat colour (spread {spread:.0f}). Regenerate on a flat background or use --rembg.", file=sys.stderr)
    # smooth background model: follows a soft vignette in the backdrop
    d0 = np.linalg.norm(lab - key, axis=-1); bgm = (d0 < tol + spread).astype(np.uint8)
    n, cc = cv2.connectedComponents(bgm); ids = np.unique(cc[edge & (bgm > 0)]); out = np.isin(cc, ids[ids > 0])
    wts = out.astype(np.float32); s = max(h, w) / 24
    bg = cv2.GaussianBlur(a * wts[..., None], (0, 0), s) / np.maximum(cv2.GaussianBlur(wts, (0, 0), s), 1e-3)[..., None]
    kb = np.median(a[edge], 0); far = cv2.GaussianBlur(wts, (0, 0), s) < .02; bg[far] = kb
    d = np.linalg.norm(lab - cv2.cvtColor(bg.astype(np.float32), cv2.COLOR_RGB2LAB), axis=-1)
    lo, hi = tol * .45, tol * 1.9; soft = np.clip((d - lo) / (hi - lo), 0, 1)
    cand = (d < tol).astype(np.uint8); n, cc, st, _ = cv2.connectedComponentsWithStats(cand); keep = np.zeros(n, bool); keep[np.unique(cc[edge & (cand > 0)])] = True
    if holes: keep |= (st[:, 4] > h * w * .0006)
    keep[0] = False; bgmask = keep[cc]
    near = cv2.dilate(bgmask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
    al = np.where(bgmask, np.minimum(soft, .0), np.where(near, soft, 1)).astype(np.float32)
    al = np.clip((cv2.GaussianBlur(al, (0, 0), .7) - .12) / .82, 0, 1)
    chroma = float(np.hypot(*key[1:]))
    if chroma > 45:                                             # green / magenta / blue screen: key on hue, then remove spill
        u = key[1:] / chroma; pr = (lab[..., 1:] @ u) / chroma; off = np.abs(lab[..., 1] * u[1] - lab[..., 2] * u[0]) / chroma
        pr = pr - off * .7; hit = cv2.dilate((bgmask | (pr > .72)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) > 0
        kill = (pr > .72) if holes else bgmask
        al = np.where(kill, 0, np.where(hit, 1 - np.clip((pr - .10) / .55, 0, 1), 1)).astype(np.float32)
        al = np.clip((cv2.GaussianBlur(al, (0, 0), .6) - .10) / .86, 0, 1)
        zone = cv2.GaussianBlur(cv2.dilate(hit.astype(np.float32), np.ones((9, 9))), (0, 0), 3)[..., None]
        K = kb > kb.mean() + .08; r = a.copy(); cap = a[..., ~K].max(-1)                   # channel limiting: gold, skin and wood keep their hue
        over = np.maximum(a[..., K].min(-1) - cap, 0); r[..., K] -= over[..., None]
        a = a * (1 - zone) + r * zone; bg = cv2.cvtColor(np.dstack([lab[..., :1] * 0 + key[0], np.zeros((h, w, 2), np.float32)]).astype(np.float32), cv2.COLOR_LAB2RGB)
    rim = cv2.dilate(bgmask.astype(np.uint8), np.ones((9, 9))).astype(bool) & ~cv2.dilate(bgmask.astype(np.uint8), np.ones((5, 5))).astype(bool)
    close = (d[rim] < tol * 2).mean() if rim.any() else 0
    if close > .12: print(f"!! {close:.0%} of the object's edge is nearly the same colour as the backdrop: expect bites. "
                          "Regenerate on a colour the object does not contain (green/magenta for stone, wood, skin; mid blue for gold), or lower --tol.", file=sys.stderr)
    n, cc, st, _ = cv2.connectedComponentsWithStats((al > .5).astype(np.uint8))        # drop specks
    if n > 1:
        big = st[1:, 4].max(); al[np.isin(cc, [i for i in range(1, n) if st[i, 4] < big * .002])] = 0
    k = np.maximum(al, .08)[..., None]; c = np.clip((a - (1 - al[..., None]) * bg) / k, 0, 1)
    solid = al > .97; wt = solid.astype(np.float32)                                       # edge pixels take the colour of the object's inside
    ins = cv2.GaussianBlur(a * wt[..., None], (0, 0), 2.2) / np.maximum(cv2.GaussianBlur(wt, (0, 0), 2.2), 1e-3)[..., None]
    ok = cv2.GaussianBlur(wt, (0, 0), 2.2) > .02; mix = ((1 - al) * .85 * ok)[..., None]; c = c * (1 - mix) + ins * mix; c[solid] = a[solid]
    return Image.fromarray((np.dstack([np.clip(c, 0, 1), al]) * 255 + .5).astype(np.uint8), "RGBA")


def sheet(rgba, out):
    w = 520; im = rgba.resize((w, int(rgba.height * w / rgba.width)), Image.LANCZOS); s = Image.new("RGB", (w * 3, im.height))
    for i, c in enumerate(("#0b1224", "#ffffff", "#e0218a")): t = Image.new("RGBA", im.size, c); t.alpha_composite(im); s.paste(t.convert("RGB"), (i * w, 0))
    s.save(out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2: raise SystemExit(__doc__)
    tol = float(a[a.index("--tol") + 1]) if "--tol" in a else 14; im = Image.open(a[0])
    if "--rembg" in a:
        from rembg import remove; r = remove(im.convert("RGB"))
    else: r = cut(im, tol, "--holes" in a)
    b = r.getbbox(); r = r.crop(b); r.save(a[1]); print(a[1], r.size, f"opaque {(np.asarray(r)[..., 3] > 250).mean():.0%}")
    if "--check" in a: sheet(r, a[a.index("--check") + 1])
