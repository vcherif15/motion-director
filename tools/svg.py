#!/usr/bin/env python3
"""SVG -> After Effects shape layers (After Effects cannot import SVG itself).
  svg.py add <film> name=file.svg ...          your own or drawn SVG
  svg.py add <film> phone=lucide:smartphone    icon sets: lucide  tabler  phosphor(-fill|-bold)  simple (brand logos)
Then in film.jsx: s.svg('phone', {w:300, x:.., y:.., fill:'#..'})"""
import json, sys, re, urllib.request
from pathlib import Path
SETS = dict(lucide='https://raw.githubusercontent.com/lucide-icons/lucide/main/icons/{}.svg', tabler='https://raw.githubusercontent.com/tabler/tabler-icons/main/icons/outline/{}.svg', simple='https://raw.githubusercontent.com/simple-icons/simple-icons/develop/icons/{}.svg',
  phosphor='https://raw.githubusercontent.com/phosphor-icons/core/main/assets/regular/{}.svg', **{'phosphor-fill': 'https://raw.githubusercontent.com/phosphor-icons/core/main/assets/fill/{}-fill.svg', 'phosphor-bold': 'https://raw.githubusercontent.com/phosphor-icons/core/main/assets/bold/{}-bold.svg'})
def convert(txt):
    from svgelements import SVG, Shape, Path as P, Move, Close, Line, CubicBezier, QuadraticBezier, Arc
    import io
    txt = txt.replace('currentColor', '#111111'); s = SVG.parse(io.StringIO(txt), reify=True); vb = s.viewbox; w, h = (vb.width, vb.height) if vb else (float(s.width), float(s.height)); sx = float(s.width) / w if vb and s.width else 1; ox, oy = 0, 0
    W, H = float(s.width or w), float(s.height or h); items = []
    for e in s.elements():
        if not isinstance(e, Shape): continue
        if e.values.get('display') == 'none': continue
        p = P(e); p.approximate_arcs_with_cubics(); subs = []; cur = None
        for g in p:
            if isinstance(g, Move):
                cur = [[[g.end.x, g.end.y]], [[0, 0]], [[0, 0]], False]; subs.append(cur)
            elif cur is None: continue
            elif isinstance(g, Close):
                cur[3] = True; a, b = cur[0][0], cur[0][-1]
                if len(cur[0]) > 2 and abs(a[0] - b[0]) + abs(a[1] - b[1]) < 1e-3 * max(W, H): cur[1][0] = cur[1][-1]; [cur[k].pop() for k in (0, 1, 2)]
            else:
                A, B = g.start, g.end
                if isinstance(g, CubicBezier): c1, c2 = g.control1, g.control2
                elif isinstance(g, QuadraticBezier): c1 = A + (g.control - A) * (2 / 3); c2 = B + (g.control - B) * (2 / 3)
                else: c1, c2 = A, B
                cur[2][-1] = [c1.x - A.x, c1.y - A.y]; cur[0].append([B.x, B.y]); cur[1].append([c2.x - B.x, c2.y - B.y]); cur[2].append([0, 0])
        rd = lambda q: [[round(x, 3) for x in v] for v in q]; subs = [[rd(a), rd(b), rd(c), d] for a, b, c, d in subs if len(a) > 1]
        if not subs: continue
        it = dict(d=subs); f, st = e.fill, e.stroke
        if f is not None and f.value is not None and f.alpha: it['fill'] = f.hexrgb if hasattr(f, 'hexrgb') else '#%02x%02x%02x' % (f.red, f.green, f.blue); 
        if it.get('fill') and f.alpha < 255: it['fop'] = round(f.alpha / 2.55, 1)
        if e.values.get('fill-rule') == 'evenodd': it['evenodd'] = True
        if st is not None and st.value is not None and st.alpha: it['stroke'] = '#%02x%02x%02x' % (st.red, st.green, st.blue); it['sw'] = round(float(e.stroke_width or 1), 3)
        if 'fill' in it or 'stroke' in it: items.append(it)
    if not items: raise SystemExit('no visible shapes in the SVG')
    return dict(w=round(W, 3), h=round(H, 3), items=items)
def add(film, pairs):
    f = Path(film) / 'art.json'; A = json.loads(f.read_text()) if f.exists() else {}
    for p in pairs:
        n, _, src = p.partition('=')
        if not src: n, src = Path(p).stem, p
        k, _, ic = src.partition(':')
        txt = urllib.request.urlopen(SETS[k].format(ic), timeout=30).read().decode() if k in SETS else Path(src).read_text()
        A[n] = convert(txt); print(f"{n}: {len(A[n]['items'])} shape group(s), {A[n]['w']:g}x{A[n]['h']:g}")
    f.write_text(json.dumps(A, separators=(',', ':')))
if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    add(sys.argv[2], sys.argv[3:])
