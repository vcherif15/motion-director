"""Space audit: measure where every thing actually is on screen, and complain when it is not considered.

The eye reads a frame as blocks of ink and blocks of air. This walks the same matrices the
renderer uses, so it knows where a layer really lands (after camera, parenting, animators and
3D projection), and it checks the things that make a frame look handmade instead of generated:
nothing collides, gaps are chosen instead of fallen into, margins are unequal on purpose, and
every word has room to be read.

  audit(film, P, mo)      -> [(level, message)]      levels: 'E' error, 'W' warning
  overlay(film, t, out)   -> annotated PNG you can look at

A deliberate exception is written the same way as in check.py:  // ok: <part of the message>
"""
from pathlib import Path
import math, re
import numpy as np

STEP = 0.1                 # seconds between geometry samples
REST = 0.012               # a box that moves less than this share of the width is "at rest"
EDGE = 0.030               # nothing belongs closer to the frame edge than this
BOTTOM = 0.075             # phone UI keeps the bottom band: content at rest should stay out of it


def _divide(M, pts):
    q = M @ np.asarray(pts, float)
    w = np.where(np.abs(q[2]) < 1e-6, 1e-6, q[2])
    return q[0] / w, q[1] / w


def spans(T, step, tol=2.2):
    """merge sample times into the runs a viewer actually sees"""
    out = []
    for t in sorted(T):
        if out and t - out[-1][1] <= step * tol:
            out[-1][1] = t
        else:
            out.append([t, t])
    return [(a, b) for a, b in out]


def _box(M, x0, y0, x1, y1):
    xs, ys = _divide(M, [[x0, x1, x1, x0], [y0, y0, y1, y1], [1, 1, 1, 1.]])
    return (float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max()))


def _ink(b, f=0.70):
    """the box from the metrics is a line box, ink is shorter: collisions are judged on ink"""
    cy = (b[1] + b[3]) / 2
    hh = (b[3] - b[1]) / 2 * f
    return (b[0], cy - hh, b[2], cy + hh)


def _inter(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return (w * h) if (w > 0 and h > 0) else 0.0


def _area(b):
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def _walk(R, C, cid, t, A, op, deep, out, hid=False):
    """collect one entry per visible thing: kind, screen box, size, text, name"""
    c = C[str(cid)]
    cam = R.cam(c, t)
    top = set()
    for L in c['layers']:
        if not L['on'] or not (L['in'] - 1e-6 <= t < L['out']) or L['kind'] in ('null', 'camera', 'audio', 'light'):
            continue
        if L['name'].startswith(('side ', 'shadow of ', 'back ', 'micro', 'probe')):
            continue
        o = op * (R.tr(L, 'ADBE Opacity', t) / 100)
        if o < 0.05:
            continue
        # a layer behind a mask or a track matte is not where its box says it is
        hidden = hid or bool((L['p'].get('ADBE Effect Parade', {}) or {}).get('list')) or bool(L.get('adj')) or bool(L.get('matte')) or bool((L['p'].get('ADBE Mask Parade', {}) or {}).get('list'))
        M, dep = R.screen(c, L, t, cam)
        m = A @ M
        sub = L['src'] and 'comp' in L['src']
        if sub and L['kind'] != 'text':
            if deep < 2 and L['w'] >= 0 and L['i'] not in top:
                top.add(L['i'])
                if deep == 0 and L['name'].lower().startswith(('bg', 'background', 'plate')):
                    continue
                _walk(R, C, L['src']['comp'], t - L['start'], m, o, deep + 1, out, hidden)
            continue
        if L['kind'] == 'text':
            d = R.v(L['p']['ADBE Text Properties']['kids']['ADBE Text Document'], t)
            s = (d['text'] or '').replace('\x03', '\r').replace('\n', '\r')
            if not s.strip():
                continue
            z = d['fontSize']
            lead = z * 1.2 if d['autoLeading'] else d['leading']
            just = d['justification']
            if R.v(L['p']['ADBE Text Properties']['kids']['ADBE Text Path Options']['kids']['ADBE Text Path'], t):
                continue                                   # type on a path: not a reading block
            for i, line in enumerate(s.split('\r')):
                if not line.strip():
                    continue
                sh = R.shape(d['font'], line)
                if not sh:
                    continue
                lw = (sh[-1][1] + sh[-1][3]) * z + d['tracking'] / 1000 * z * len(line)
                x0 = {7413: 0, 7414: -lw, 7415: -lw / 2}[just]
                ci = sum(len(x) + 1 for x in s.split('\r')[:i])
                ws = _words(R, m, d, line, x0, i * lead, z, _anim(R, L, t, line, ci, len(s)))
                live = [bx for bx, al in ws if al >= 0.92]
                if not live:
                    continue                                   # everything in this line is animated away
                xs = [bx[0] for bx in live] + [bx[2] for bx in live]
                ys = [bx[1] for bx in live] + [bx[3] for bx in live]
                out.append(dict(kind='text', deep=deep, o=o, z=z, s=line.strip(), name=L['name'], hidden=hidden, z3=(float(np.asarray(dep)[2,3]) if dep is not None else None),
                                box=(min(xs), min(ys), max(xs), max(ys)), words=live))
        elif L['kind'] in ('solid', 'footage'):
            if L['kind'] == 'solid' and min(L['w'], L['h']) > 0.94 * max(c['w'], c['h']):
                continue                                   # the ground colour is not an object
            out.append(dict(kind='art', deep=deep, o=o, z=None, s=L['name'], name=L['name'], hidden=hidden, z3=(float(np.asarray(dep)[2,3]) if dep is not None else None),
                            box=_box(m, 0, 0, L['w'], L['h']), words=None))


def _anim(R, L, t, line, base=0, total=1):
    """how much of each character the layer's text animators leave on screen at t.
    This uses the renderer's own selector maths (tools/render.py), so a word that a reveal or a
    hide has taken away is not counted as a block on screen - whatever its advance box says."""
    n = max(1, len(line))
    a = [1.0] * n
    try:
        A = R.animators(L, t)
    except Exception:
        return a
    for S, pr in A:
        op = pr.get('ADBE Text Opacity')
        if op is None or not S:
            continue
        for i in range(n):
            g = 0.0
            for sel in S:
                try:
                    g = max(g, float(R.amount(sel, base + i, max(1, total))))
                except Exception:
                    g = 0.0
            a[i] *= 1.0 + g * (op / 100.0 - 1.0)
    return a


def _words(R, m, d, line, x0, y, z, al=None):
    """per-word boxes: this is how "a word gets into a word" is found. Returns (box, alpha)"""
    def width(s):
        g = R.shape(d['font'], s)
        return ((g[-1][1] + g[-1][3]) * z + d['tracking'] / 1000 * z * len(s)) if g else 0.0
    sp = width(' ') or z * 0.3
    out, pos, ci = [], 0.0, 0
    for part in line.split(' '):
        if part == '':
            pos += sp
            ci += 1
            continue
        wid = width(part)
        a = (sum(al[ci:ci + len(part)]) / max(1, len(part))) if al is not None else 1.0
        if wid > 0:
            xs, ys = _divide(m, [[x0 + pos, x0 + pos + wid] * 2, [y - z * .7, y + z * .05] * 2, [1, 1, 1, 1.]])
            out.append(((float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max())), a))
        pos += wid + sp
        ci += len(part) + 1
    return out or None


def _is_bg(it, w, h):
    """the ground is not a thing to place: full-bleed colour, plates, walls"""
    n = it['name'].lower()
    return (it['kind'] == 'art' and (n.startswith(('bg', 'back', 'plate', 'wall', 'floor', 'sky', 'ground', 'paper', 'wash', 'grade'))
            or _area(it['box']) > 0.90 * w * h))


def audit(film, P, mo, fast=False):
    """returns [(level, message)]: level 'E' blocks pack, 'W' is for the director to look at"""
    R = mo.renderer(film, P, 1, 1)
    C = P['comps']
    M = C[str(P['main'])]
    w, h, dur = M['w'], M['h'], M['dur']
    short = min(w, h)
    times = [round(i * STEP + 0.02, 3) for i in range(int(dur / STEP))]
    per = {}
    for t in times:
        items = []
        _walk(R, C, P['main'], t, np.eye(3), 1.0, 0, items)
        per[t] = items
    # group the samples of the same thing across time
    live = {}
    for t in times:
        for it in per[t]:
            it['bg'] = _is_bg(it, w, h)
            b = it['box']
            it['vis'] = it['o'] > 0.8 and _inter(b, (0, 0, w, h)) > 0.02 * max(1, _area(it['box']))
            # a block that runs past both side edges is a page shown close-up, not a placed block
            it['bleed'] = b[2] - b[0] > w or (b[0] < -0.01 * w and b[2] > 1.01 * w)
            live.setdefault((it['deep'], it['name'], it['s'][:24]), []).append((t, it))
    # a thing that sits still is the thing the viewer reads; only then is its place a decision
    for seq in live.values():
        peak = max(it['o'] for _, it in seq)
        for (t, it), (tn, nx) in zip(seq, seq[1:] + seq[-1:]):
            it['read'] = (it['kind'] == 'text' and peak > 0.8 and len(it['s'].split()) <= 7
                          and not (it['s'].strip().isdigit() and it['z'] and it['z'] > 0.16 * short)
                          and 'ghost' not in it['name'].lower())
            it['rest'] = it['vis'] and not it['bg'] and max(abs(a - b) for a, b in zip(it['box'], nx['box'])) < REST * w
    F = []
    # ---- the measured frame of each thing, while it rests
    for (deep, name, s), seq in live.items():
        if deep > 1:
            continue
        rest = [(t, it) for t, it in seq if it['rest']]
        if len(rest) < 3:
            continue
        t, it = rest[len(rest) // 2]
        b = it['box']
        nm = f'"{it["s"][:30]}" ({name})'
        left, right, top, bot = b[0] / w, (w - b[2]) / w, b[1] / h, (h - b[3]) / h
        wide = (b[2] - b[0]) / w
        ins = _inter(b, (0, 0, w, h)) / max(_area(b), 1e-6)
        if ins < 0.86 or (b[0] < -0.01 * w and b[2] > 1.01 * w):
            continue                                    # entering, leaving, or a page shown macro: not a placed block                                    # entering or leaving: not a placed frame yet
        if not it['read'] and it['kind'] != 'text':
            continue
        if min(left, right) < 0.004 and wide < 0.97:
            F.append(('E', f'cut at the edge: {nm} at {t:.1f}s (margin {min(left, right) * 100:.1f}%). Nothing of a reading block may leave the frame'))
        elif min(left, right) < EDGE:
            F.append(('W', f'inside the unsafe edge: {nm} at {t:.1f}s ({min(left, right) * 100:.1f}% margin, keep 5%)'))
        if h > w and bot < BOTTOM and top > 0.06 and wide < 0.94:
            F.append(('W', f'in the caption band: {nm} at {t:.1f}s is {bot * 100:.1f}% from the bottom, where the app draws its own buttons'))
        if 0.040 < abs(left - right) < 0.10 and min(left, right) > 0.10 and wide < 0.7:
            F.append(('W', f'off-centre by accident: {nm} at {t:.1f}s sits {left * 100:.0f}% from the left and {right * 100:.0f}% from the right. Centre it or make the offset big enough to read as a choice'))
    # ---- word into word, line into line, thing into thing, only while both rest
    hit = {}
    gaps = {}
    letters = {}
    for t in times:
        items = [it for it in per[t] if it['rest'] and it['o'] > 0.92 and not it.get('hidden') and not it.get('bleed')]
        for i in range(len(items)):
            a = items[i]
            for j in range(i + 1, len(items)):
                b = items[j]
                if a['s'] == b['s'] and a['name'] == b['name']:
                    continue
                bx = _ink(a['box']) if a['kind'] == 'text' else a['box']
                by = _ink(b['box']) if b['kind'] == 'text' else b['box']
                ov = _inter(bx, by)
                small = min(_area(bx), _area(by))
                if small <= 0 or ov <= 0:
                    continue
                if a['kind'] == 'text' and b['kind'] == 'text':
                    same_plane = a.get('z3') is None or b.get('z3') is None or abs(a['z3'] - b['z3']) < 0.12 * short
                    if ov > 0.10 * small and same_plane and (a.get('read') and b.get('read') or a['name'] == b['name']):
                        hit.setdefault(tuple(sorted([(a['name'], a['s']), (b['name'], b['s'])])), []).append(t)
                elif a['kind'] == 'art' and b['kind'] == 'art':
                    pass                                                       # overlapping cards, collages and stacks are a look, not a mistake
        # inside one line: tracking or a too-tight column makes letters bite each other
        for it in items:
            if it['kind'] != 'text' or not it['words'] or it['o'] < 0.92:
                continue
            for x, y in zip(it['words'], it['words'][1:]):
                ov = _inter(x, y)
                if ov > 0.10 * min(_area(x), _area(y)):
                    letters.setdefault((it['name'], it['s'], len(x)), []).append((t, ov ** .5))
                    break
        # stacked lines from different layers: chosen gap or fallen-into gap
        lines = sorted([it for it in items if it['kind'] == 'text' and it.get('read')], key=lambda it: it['box'][1])
        # a stack is judged inside one compositional space: type in a card and the headline are not one column
        for a, b in zip(lines, lines[1:]):
            if a['deep'] != b['deep']:
                continue
            gp = _ink(b['box'])[1] - _ink(a['box'])[3]
            same = a.get('z3') is None or b.get('z3') is None or abs(a['z3'] - b['z3']) < 0.12 * short
            if same and min(a['z'], b['z']) > 0.035 * short and -0.02 * h < gp < 0.05 * short and a['name'] != b['name']:
                gaps.setdefault(tuple(sorted([(a['name'], a['s']), (b['name'], b['s'])])), []).append((t, gp))
    for (n, txt, k), G in letters.items():
        T = [t for t, _ in G]
        for x, y in spans(T, STEP, 2.2):
            if y - x >= 0.2:
                ov = max(v for t, v in G if x <= t <= y)
                F.append(('E', f"letters collide in \"{txt[:26]}\" at {x:.1f}-{y:.1f}s: words overlap by {ov:.0f}px. Give it tracking, or widen the column"))

    for (a, b), T in hit.items():
        for x, y in spans(T, STEP, 2.2):
            if y - x >= 0.28:
                F.append(('W', f'words collide: "{a[1][:22]}" and "{b[1][:22]}" at {x:.1f}-{y:.1f}s, {"same" if a[0]==b[0] else "two"} layers. Space is the design: move one'))
    for (a, b), G in gaps.items():
        T = [t for t, _ in G]
        for x, y in spans(T, STEP, 2.2):
            if y - x >= 0.28:
                g0 = min(v for t, v in G if x <= t <= y)
                F.append(('W', f'two blocks almost touch at {x:.1f}-{y:.1f}s: "{a[1][:18]}" / "{b[1][:18]}" gap {g0:.0f}px. Make it a decision: 0.6x the type size or more'))

    # ---- air: how much of the frame is left empty while the picture rests
    busy = []
    for t in times:
        items = [it for it in per[t] if it['vis'] and not it['bg'] and it['deep'] <= 1]
        if len(items) < 4:
            continue
        air = [it for it in items if not it.get('bleed')]        # a page shown macro is not a placed block
        if not air:
            continue
        u = (min(it['box'][0] for it in air), min(it['box'][1] for it in air),
             max(it['box'][2] for it in air), max(it['box'][3] for it in air))
        cover = _area(u) / (w * h)
        if cover > 0.74:
            busy.append((t, cover))
    runs = []
    for t, cover in busy:
        if runs and t - runs[-1][1][0] <= 0.25:
            runs[-1][1] = (t, max(runs[-1][1][1], cover))
        else:
            runs.append([t, (t, cover)])
    for a, (b, cover) in runs:
        if b - a >= 0.6:
            F.append(('W', f'no air at {a:.1f}-{b:.1f}s: the blocks span {cover * 100:.0f}% of the frame. Cut one element, or pull the camera back so the space reads as chosen'))
    dedup = {}
    for lv, msg in F:
        dedup.setdefault((lv, msg.split(' at ')[0][:72]), (lv, msg))
    # a deliberate exception, written exactly as in check.py:  // ok: <part of the message>
    ok = [m.strip() for m in re.findall(r'//\s*ok:\s*(.+)', (Path(film) / 'film.jsx').read_text('utf-8'))]
    return [r for r in dedup.values() if not any(o in r[1] for o in ok)]


def overlay(film, t, out=None):
    """draw the measured boxes, margins and gaps so you can see what the code sees"""
    from PIL import Image, ImageDraw
    import mo
    P, _ = mo.sim(film)
    R = mo.renderer(film, P, 1, 1)
    C = P['comps']
    M = C[str(P['main'])]
    w, h = M['w'], M['h']
    im = Image.fromarray(np.asarray(mo.png(R.frame(t))).copy()).resize((w, h))
    items = []
    _walk(R, C, P['main'], t, np.eye(3), 1.0, 0, items)
    d = ImageDraw.Draw(im)
    for it in items:
        x0, y0, x1, y1 = it['box']
        col = (90, 220, 255) if it['kind'] == 'text' else (255, 190, 60)
        d.rectangle([x0, y0, x1, y1], outline=col, width=3)
        if it['words']:
            for (a, b, c, e) in it['words']:
                d.rectangle([a, b, c, e], outline=(255, 90, 160), width=2)
        d.text((x0 + 4, max(0, y0 - 22)), it['s'][:22], fill=col)
    for m in (0.05, 0.03):
        d.rectangle([m * w, m * h, (1 - m) * w, (1 - m) * h], outline=(255, 255, 255, 90), width=1)
    d.rectangle([0, h - BOTTOM * h, w, h], outline=(255, 80, 80), width=2)
    d.text((10, 10), f't={t:.2f}s  {len(items)} things', fill=(255, 255, 255))
    out = out or str(film) + f'/layout_{t:.2f}.png'
    im.save(out)
    return out


if __name__ == '__main__':
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import mo
    f = Path(sys.argv[1])
    if '--t' in sys.argv:
        t = float(sys.argv[sys.argv.index('--t') + 1])
        print(overlay(f, t, sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else None))
    else:
        P, _ = mo.sim(f)
        F = audit(f, P, mo)
        for lv, msg in F:
            print('ERROR' if lv == 'E' else 'WARN ', msg)
        print('LAYOUT OK' if not F else f'LAYOUT: {len(F)} to look at')
