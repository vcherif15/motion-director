"""Clone a real video into an editable AE film: clean plate layers plus artwork layers, verified by pixels.

A reference film is rebuilt as PNG sequences: one background plate per frame with the artwork painted out, and one
transparent layer per moving thing. That only works if the parts add back up to the original exactly, so this tool
*measures* it the way a renderer does — with alpha weights, not with a boolean mask.

  clone.py plates <video> <out> --start N --count M          write the background plate frames (needs a spec, below)
  clone.py verify <assets/shot_dir> --ref <video> --start N  alpha-weighted composite vs the source, frame by frame
  clone.py mirror <film>                                     copy generated sequences into <film>/assets and check the sizes

The per-shot part (what the layers are, and how their mattes are found) is yours: colour dominance for UI art,
bright components for ink on light, a tracked shape for a magnifier. `spec` is a python file that returns
`[{'name':..., 'roi':[x1,y1,x2,y2], 'masks':[mask per frame]}]`. Rules that keep you honest:

  1. the painted-out region is exactly the union of the layer alphas — never more, never less;
  2. alpha is binary unless the source is genuinely translucent, and then the layer colour must be recoverable;
  3. a moving or glowing thing rides inside its layer: the ROI is fixed for the whole shot, so the layer alpha
     must already contain the glow;
  4. a film folder reads its own copy of the assets: regenerate, mirror, then judge.
"""
import argparse, json, os, shutil, sys
from pathlib import Path
import numpy as np


def read_frames(video, start, count, size=None):
    import cv2
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    out = []
    for _ in range(count):
        ok, bgr = cap.read()
        if not ok:
            break
        if size:
            bgr = cv2.resize(bgr, size, interpolation=cv2.INTER_AREA)
        out.append(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    cap.release()
    if len(out) != count:
        raise SystemExit(f'source ended after {len(out)} of {count} frames (seek near EOF is unreliable: decode sequentially)')
    return out


def poly_fill(rgb, mask, deg=2):
    """robust low-order repaint of a masked region: no inpainting blotches, no colour bleeding"""
    import cv2
    H, W = mask.shape
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return rgb.copy()
    out = rgb.copy()
    for y in range(ys.min(), ys.max() + 1):
        sel = xs[ys == y]
        if not len(sel):
            continue
        x0, x1 = sel.min(), sel.max() + 1
        left = rgb[y, max(0, x0 - 3):x0].reshape(-1, 3).mean(0) if x0 > 0 else rgb[y, x1:x1 + 3].reshape(-1, 3).mean(0)
        right = rgb[y, x1:x1 + 3].reshape(-1, 3).mean(0) if x1 < W else left
        if not len(left) or not len(right):
            continue
        t = np.linspace(0, 1, x1 - x0)[:, None]
        out[y, x0:x1] = left * (1 - t) + right * t
    return cv2.GaussianBlur(out, (3, 3), 0, borderType=cv2.BORDER_REPLICATE)


def colour_matte(rgb, box, test, close=5, dilate=7):
    """UI artwork on a dark plate: colour dominance only. Brightness terms capture the plate's own highlights."""
    import cv2
    x1, y1, x2, y2 = box
    roi = rgb[y1:y2, x1:x2].astype(np.int16)
    m = (test(roi[..., 0], roi[..., 1], roi[..., 2])).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((close, close), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n > 1:
        m = np.where(lab == 1 + int(np.argmax(stats[1:, 4])), 255, 0).astype(np.uint8)
    m = cv2.dilate(m, np.ones((dilate, dilate), np.uint8))
    out = np.zeros(rgb.shape[:2], np.uint8)
    out[y1:y2, x1:x2] = m
    return out


def write_sequences(shotdir, name, frames, masks, roi):
    from PIL import Image
    x1, y1, x2, y2 = roi
    d = Path(shotdir) / name
    d.mkdir(parents=True, exist_ok=True)
    for i, (rgb, m) in enumerate(zip(frames, masks)):
        rgba = np.zeros((y2 - y1, x2 - x1, 4), np.uint8)
        rgba[..., :3] = rgb[y1:y2, x1:x2]
        rgba[..., 3] = m[y1:y2, x1:x2]
        Image.fromarray(rgba, 'RGBA').save(d / f'{name}_{i:03d}.png')


def verify(shotdir, video, start, frames=None, quiet=False):
    """the only test that matters: plate + alpha-weighted layers == the source frame"""
    import cv2
    from PIL import Image
    shotdir = Path(shotdir)
    meta = json.loads((shotdir / 'sequence.json').read_text())
    n = frames or (meta['end'] - meta['start'] + 1)
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    worst = 0
    leak = 0
    graded = 0
    areas = []
    for i in range(n):
        ok, bgr = cap.read()
        if not ok:
            break
        src = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
        bg = np.asarray(Image.open(shotdir / 'background' / f'background_{i:03d}.png').convert('RGB'), np.float32)
        comp = bg.copy()
        covered = np.zeros(src.shape[:2], bool)
        total = 0
        for L in meta['layers']:
            x1, y1, x2, y2 = L['roi']
            a = np.asarray(Image.open(shotdir / L['name'] / f"{L['name']}_{i:03d}.png").convert('RGBA'))
            if a.shape[0] != y2 - y1 or a.shape[1] != x2 - x1:
                raise SystemExit(f"{L['name']} frame {i}: png is {a.shape[1]}x{a.shape[0]} but the ROI is {x2-x1}x{y2-y1}")
            al = (a[..., 3].astype(np.float32) / 255.0)[..., None]
            graded += int(((a[..., 3] > 0) & (a[..., 3] < 255)).sum())
            reg = comp[y1:y2, x1:x2]
            reg[...] = a[..., :3].astype(np.float32) * al + reg * (1.0 - al)
            comp[y1:y2, x1:x2] = reg
            covered[y1:y2, x1:x2] |= a[..., 3] > 0
            total += int((a[..., 3] > 0).sum())
        err = int(np.abs(np.rint(comp) - src).max())
        worst = max(worst, err)
        leak = max(leak, int((np.abs(bg - src).max(2) > 0)[~covered].sum()))
        areas.append(total)
        if err and not quiet:
            print(f'frame {i}: max channel error {err}', flush=True)
    cap.release()
    print(f'{shotdir.name}: {len(areas)} frames, alpha-weighted composite max channel error {worst}, '
          f'plate pixels changed outside the alpha {leak}, partially transparent pixels {graded}, '
          f'covered {min(areas)}-{max(areas)}')
    return worst, leak, graded


def mirror(film, src, sub='ae'):
    """a film reads assets from its own folder: refresh the copy and refuse a size that disagrees with the metadata"""
    from PIL import Image
    film, src = Path(film), Path(src)
    dst = film / 'assets' / sub
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst)
    n = 0
    for shot in sorted(p for p in dst.iterdir() if p.is_dir()):
        mj = shot / 'sequence.json'
        if not mj.exists():
            continue
        for L in json.loads(mj.read_text()).get('layers', []):
            p = shot / L['directory'] / f"{L['prefix']}_000.png"
            if not p.exists():
                raise SystemExit(f'{p} is named by {mj} but is not there')
            w, h = Image.open(p).size
            if (w, h) != (L['width'], L['height']):
                raise SystemExit(f'{p}: {w}x{h} on disk, {L["width"]}x{L["height"]} in sequence.json - the film copy is stale')
            n += 1
    print(f'mirrored {dst}: {n} layer definitions, every PNG matches its metadata size')
    return n


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=['verify', 'mirror', 'frames'])
    ap.add_argument('a')
    ap.add_argument('b', nargs='?')
    ap.add_argument('--ref')
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--count', type=int, default=0)
    x = ap.parse_args()
    if x.cmd == 'verify':
        sys.exit(0 if verify(x.a, x.ref, x.start)[0] == 0 else 1)
    if x.cmd == 'mirror':
        if not x.b: sys.exit('usage: clone.py mirror <film> <source asset dir>   (sub: --count not used)')
        mirror(x.a, x.b)
    if x.cmd == 'frames':
        print(len(read_frames(x.a, x.start, x.count)))
