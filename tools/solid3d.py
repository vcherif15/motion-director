#!/usr/bin/env python3
"""A real 3D object, rendered by code to a transparent, looping image sequence (After Effects plays it as footage).
  solid3d.py <film> name=star      built-in forms: star flower heart pill ring sphere cube drop bolt check play plus
  solid3d.py <film> name=logo.svg | name=lucide:music | name="text:A" --font file.ttf
     --style puffy|block      puffy = inflated balloon, block = extruded with soft edges
     --material gloss|matte|chrome|gold|glass      --color '#ff3b1f'
     --move turn|sway|spin    turn = full turn, sway = swings left and right, spin = tumbles     --frames 60 --size 700
     --light '#ffffff'        colour of the big lamp         --still    only one picture
Writes assets/3d/<name>_000.png ... In film.jsx:  s.image('3d/<name>_000.png', {seq: true, w: 620, x: .., y: ..})
Look at the check picture it prints before using it."""
import argparse, math, sys, os
from pathlib import Path
import numpy as np, cv2
N = 640; EXT = 1.35                                        # silhouette map: N px across -EXT..EXT
def forms(kind, font):
    import skia
    p = skia.Path(); a = np.linspace(0, 2 * np.pi, 240, endpoint=False)
    def poly(x, y): p.addPoly([skia.Point(float(u), float(v)) for u, v in zip(x, y)], True)
    if kind == 'star': r = 1 / (np.abs(np.cos(a * 2.5 + np.pi / 4 * 0)) * .75 + .62); r = .62 + .38 * (.5 + .5 * np.cos(5 * (a + np.pi / 2))) ** .8; poly(np.cos(a) * r, np.sin(a) * r)
    elif kind == 'flower': r = .78 + .22 * np.cos(7 * (a + np.pi / 2)); poly(np.cos(a) * r, np.sin(a) * r)
    elif kind == 'heart': x = 16 * np.sin(a) ** 3; y = -(13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)); poly(x / 17, (y - 2.5) / 17)
    elif kind == 'pill': p.addRoundRect(skia.Rect.MakeLTRB(-1, -.42, 1, .42), .42, .42)
    elif kind == 'ring': p.addCircle(0, 0, 1); p.addCircle(0, 0, .52); p.setFillType(skia.PathFillType.kEvenOdd)
    elif kind in ('sphere', 'cube'): p.addCircle(0, 0, 1) if kind == 'sphere' else p.addRoundRect(skia.Rect.MakeLTRB(-.72, -.72, .72, .72), .1, .1)
    elif kind == 'drop': y = -np.cos(a); poly(np.sin(a) * np.sin(a / 2) ** 1.4 * .95, -np.cos(a) * .98)
    elif kind == 'bolt': poly([.22, -.62, -.08, -.24, .62, .06, .36], [-1, .12, .12, 1, -.2, -.2, -1])
    elif kind == 'check': q = skia.Path(); q.moveTo(-.68, .05); q.lineTo(-.18, .52); q.lineTo(.7, -.5); skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=.42, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join).getFillPath(q, p)
    elif kind == 'play': q = skia.Path(); q.moveTo(-.42, -.6); q.lineTo(.62, 0); q.lineTo(-.42, .6); q.close(); skia.Paint(Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=.4, StrokeJoin=skia.Paint.kRound_Join).getFillPath(q, p)
    elif kind == 'plus': p.addRoundRect(skia.Rect.MakeLTRB(-1, -.32, 1, .32), .3, .3); q = skia.Path(); q.addRoundRect(skia.Rect.MakeLTRB(-.32, -1, .32, 1), .3, .3); p = skia.Op(p, q, skia.PathOp.kUnion_PathOp)
    elif kind.startswith('text:'):
        tf = skia.Typeface.MakeFromFile(font) if font else skia.Typeface('Arial', skia.FontStyle.Bold()); f = skia.Font(tf, 200); x = 0
        for g, w in zip(f.textToGlyphs(kind[5:]), f.getWidths(f.textToGlyphs(kind[5:]))): q = f.getPath(g); (q and p.addPath(q, x, 0)); x += w
    else:
        import svg, urllib.request
        if Path(kind).exists(): t = Path(kind).read_text()
        elif ':' in kind: t = urllib.request.urlopen(svg.SETS[kind.split(':')[0]].format(kind.split(':')[1]), timeout=30).read().decode()
        else: sys.exit(f'unknown form {kind}')
        d = svg.convert(t)
        for it in d['items']:
            q = skia.Path(); 
            for v, i, o, c in it['d']:
                q.moveTo(*v[0]); n = len(v)
                for k in range(n if c else n - 1): b = (k + 1) % n; q.cubicTo(v[k][0] + o[k][0], v[k][1] + o[k][1], v[b][0] + i[b][0], v[b][1] + i[b][1], *v[b])
                if c: q.close()
            if it.get('evenodd'): q.setFillType(skia.PathFillType.kEvenOdd)
            if it.get('stroke'): r = skia.Path(); skia.Paint(Style=skia.Paint.kStroke_Style, StrokeWidth=it['sw'] * 1.6, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join).getFillPath(q, r); q = r
            p.addPath(q)
    b = p.computeTightBounds(); k = (1.3 if kind == 'cube' else 2) / max(b.width(), b.height()); m = skia.Matrix(); m.setScale(k, k); m.preTranslate(-b.centerX(), -b.centerY()); p.transform(m)
    s = skia.Surface(N * 2, N * 2); c = s.getCanvas(); c.clear(0); c.translate(N, N); c.scale(N / EXT, N / EXT); c.drawPath(p, skia.Paint(AntiAlias=True, Color=0xffffffff)); im = s.toarray()[:, :, 3]
    ins = cv2.distanceTransform((im > 127).astype(np.uint8), cv2.DIST_L2, 5); out = cv2.distanceTransform((im <= 127).astype(np.uint8), cv2.DIST_L2, 5)
    d = cv2.resize((out - ins).astype(np.float32), (N, N), interpolation=cv2.INTER_AREA) * EXT / N; return cv2.GaussianBlur(d, (0, 0), 1.4)
def hx(c): c = c.lstrip('#'); return (np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)]) / 255.) ** 2.2
def look(M, x, y):
    n = len(x); w = 1024; h = -(-n // w); u = np.zeros((h * w,), np.float32); v = u.copy(); u[:n] = (x / EXT + 1) * N / 2 - .5; v[:n] = (y / EXT + 1) * N / 2 - .5
    return cv2.remap(M, u.reshape(h, w), v.reshape(h, w), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).ravel()[:n]
def frame(a):
    D, H, A, i, st = a; S = A.size * 2; u = i / A.frames * 2 * math.pi
    ry, rx = {'turn': (u, .16), 'sway': (.55 * math.sin(u), .14 + .1 * math.cos(u)), 'spin': (u, .35 * math.sin(u) + .2)}[A.move]; rz = .1 * math.sin(u) if A.move != 'turn' else 0
    if A.still: ry, rx, rz = -.5, .22, -.08
    cy, sy, cx, sx, cz, sz = math.cos(ry), math.sin(ry), math.cos(rx), math.sin(rx), math.cos(rz), math.sin(rz)
    R = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); R = R.astype(np.float32)
    g = (np.arange(S, dtype=np.float32) + .5) / S * 2 - 1; X, Y = np.meshgrid(g * 1.32, g * 1.32); o = np.stack([X * 0, Y * 0, X * 0 - 5.2], -1); d = np.stack([X / 5.2, Y / 5.2, X * 0 + 1], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True); keep = X * X + Y * Y < 1.75; o = o[keep] @ R; d = d[keep] @ R; n = len(o); depth = A.depth
    def f(p):
        if A.form == 'sphere': return np.linalg.norm(p, axis=1) - 1
        if st == 'puffy': return (np.abs(p[:, 2]) - look(H, p[:, 0], p[:, 1])) * .55
        r = A.edge; q = np.stack([look(D, p[:, 0], p[:, 1]) + r, np.abs(p[:, 2]) - depth + r], 1); return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    t = np.full(n, 3.7, np.float32); act = np.arange(n); hit = np.zeros(n, bool)
    for k in range(90):
        v = f(o[act] + d[act] * t[act, None]); t[act] += np.clip(v, -.05, .16) if st != 'puffy' else np.clip(v, -.03, .055); h = np.abs(v) < .0012; hit[act[h]] = True; act = act[(~h) & (t[act] < 6.9)]
        if not len(act): break
    q = np.nonzero(hit)[0]; p = o[q] + d[q] * t[q, None]; e = .006; G = np.stack([f(p + np.eye(3, dtype=np.float32)[j] * e) - f(p - np.eye(3, dtype=np.float32)[j] * e) for j in range(3)], 1); G /= np.linalg.norm(G, axis=1, keepdims=True) + 1e-9
    nn = G @ R.T; v = d[q] @ R.T; back = (nn * v).sum(1) > 0; nn[back] *= 0.2; nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9
    r = v - 2 * (nn * v).sum(1, keepdims=True) * nn; F = np.clip(1 + (nn * v).sum(1), 0, 1); s = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); L = hx(A.light)
    def env(r, w):          # studio: big lamp above left, strip on the right, bright floor card, dark room
        x, y, z = r.T; top = s(.35 - w, .35 + w, -y - .15 * x) * s(-.9 - w, -.5 + w, -x * .4 - z * .3 + .2); strip = s(.55 - w, .55 + w, x) * s(.95 + w, .8 - w, x) * s(-.75, -.2, -y) * .9; floor = s(.1, 1, y) * .28; return (.07 + .1 * (1 - y) * .5)[:, None] + top[:, None] * 1.5 * L + strip[:, None] * 1.1 + floor[:, None]
    lam = np.clip(nn @ np.array([-.45, -.75, -.5]), 0, 1); fill = np.clip(nn @ np.array([.8, .1, -.55]), 0, 1); base = hx(A.color); m = A.material; hh = np.array([-.45, -.75, -.5]) - v; hh /= np.linalg.norm(hh, axis=1, keepdims=True); hl = np.clip((nn * hh).sum(1), 0, 1)
    dif = base * (.26 + .85 * lam * 1 + .28 * fill)[:, None] * np.where(True, 1, 1); fr = (.045 + .955 * F ** 5)[:, None]
    if m == 'gloss': c = dif + env(r, .05) * fr * 1.0 + (hl ** 260)[:, None] * 1.3 * L + (env(r, .05) * .012)
    elif m == 'matte': c = dif * 1.05 + (F ** 3)[:, None] * .1 * base + (hl ** 14)[:, None] * .05
    elif m in ('chrome', 'gold'): b = np.array([.92, .94, .97]) if m == 'chrome' else np.array([1., .68, .22]); E_ = env(r, .07); c = b * (E_ * .95 + (s(-.2, .15, r[:, 1]) * s(.5, .2, r[:, 1]))[:, None] * -.05) + (hl ** 200)[:, None] * .9; c = c * (1 + 0 * F[:, None]) + fr * .15
    else: tint = base * .8 + .2; c = tint * (.2 + .55 * (F ** 1.6)[:, None]) + env(r, .04) * (.12 + .9 * F ** 3)[:, None] + (hl ** 300)[:, None] * 1.4 + base * (.35 + np.clip(-lam * .3 + fill * .6, 0, 1))[:, None] * .8
    c = np.maximum(c, 0); c = c * (1 + c / 6) / (1 + c * .62) if m != 'matte' else c / (1 + c * .12); c = np.clip(c, 0, 1) ** (1 / 2.2); al = np.ones(len(q)) if m != 'glass' else np.clip(.5 + .7 * F ** 1.3 + hl ** 200, 0, 1)
    I = np.zeros((S * S, 4), np.float32); ids = np.nonzero(keep.ravel())[0][q]; I[ids, :3] = c * al[:, None]; I[ids, 3] = al; I = cv2.resize(I.reshape(S, S, 4), (A.size, A.size), interpolation=cv2.INTER_AREA); I[:, :, :3] /= np.maximum(I[:, :, 3:], 1e-4); im = (np.clip(I, 0, 1) * 255 + .5).astype(np.uint8); cv2.imwrite(str(A.out / f'{A.name}_{i:03d}.png'), im[:, :, [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 6]); return i
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('film'); p.add_argument('what'); p.add_argument('--font'); p.add_argument('--style', default='puffy', choices=['puffy', 'block']); p.add_argument('--material', default='gloss', choices=['gloss', 'matte', 'chrome', 'gold', 'glass']); p.add_argument('--color', default='#ff3b1f'); p.add_argument('--light', default='#ffffff'); p.add_argument('--move', default='sway', choices=['turn', 'sway', 'spin']); p.add_argument('--frames', type=int, default=60); p.add_argument('--size', type=int, default=700); p.add_argument('--depth', type=float); p.add_argument('--edge', type=float, default=.09); p.add_argument('--still', action='store_true'); A = p.parse_args()
    A.name, _, A.form = A.what.partition('='); A.form = A.form or A.name; A.out = Path(A.film) / 'assets' / '3d'; A.out.mkdir(parents=True, exist_ok=True)
    for f in A.out.glob(A.name + '_*.png'): f.unlink()
    if A.form in ('cube',): A.style = 'block'; A.depth = A.depth or .65; A.edge = max(A.edge, .16)
    A.depth = A.depth or .28; D = forms(A.form, A.font); ins = np.maximum(-D, 0); W = min(float(ins.max()), .42); x = np.clip(ins / W, 0, 1); H = np.sqrt(np.maximum(1 - (1 - x) ** 2, 0)) * W * .92 - np.maximum(D, 0) * 1.2; H = cv2.GaussianBlur(H.astype(np.float32), (0, 0), 7 if A.style == 'puffy' else 1) - .012
    if A.still: A.frames = 1
    from multiprocessing import get_context
    J = [(D, H, A, i, A.style) for i in range(A.frames)]
    if len(J) == 1: frame(J[0])
    else:
        with get_context('fork').Pool(os.cpu_count() or 1) as P: P.map(frame, J, chunksize=2)
    pick = [cv2.imread(str(A.out / f'{A.name}_{i:03d}.png'), -1) for i in ([0] if A.still else [0, A.frames // 6, A.frames // 3, A.frames // 2, A.frames * 3 // 4])]; Z = []
    for k, im in enumerate(pick): im = cv2.resize(im, (300, 300), interpolation=cv2.INTER_AREA); a = im[:, :, 3:] / 255.; Z.append((im[:, :, :3] * a + (1 - a) * (28 if k % 2 else 236)).astype(np.uint8))
    chk = Path(A.film) / '.work' / f'3d_{A.name}.png'; chk.parent.mkdir(exist_ok=True); cv2.imwrite(str(chk), np.hstack(Z)); print(f'{len(J)} pictures: assets/3d/{A.name}_000.png   check picture: {chk}')
if __name__ == '__main__': main()
