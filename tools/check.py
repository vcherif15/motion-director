"""Quality rules for a film: runs the script in the strict stand-in, then looks at keys, text and pictures.
ERROR = must be fixed, pack refuses. WARN = look at that moment and decide. A deliberate exception: write  // ok: <part of the message>  in film.jsx."""
import json, math, re, sys
from pathlib import Path
import numpy as np
LINK = {'ADBE Position', 'ADBE Scale', 'ADBE Rotate Z', 'ADBE Rotate X', 'ADBE Rotate Y', 'ADBE Anchor Point', 'ADBE Opacity'}
EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\u2B55\uFE0F]')
def props(n, mn=''):
    if isinstance(n, dict):
        if 'keys' in n and 's' in n: yield mn, n
        for k in ('kids',):
            for m, c in (n.get(k) or {}).items(): yield from props(c, m)
        for c in n.get('list') or []: yield from props(c, c.get('mn', ''))
def lum(c): c = np.asarray(c[:3], float); c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); return float(c @ [.2126, .7152, .0722])
def spans(T, step, tol=1.6):
    out = []
    for t in T:
        if out and t - out[-1][1] <= step * tol: out[-1][1] = t
        else: out.append([t, t])
    return out
def run(film, fast=False):
    import mo, skia
    film = Path(film); E, W = [], []; P, res = mo.sim(film); src = (film / 'film.jsx').read_text('utf-8'); ok = [m.strip() for m in re.findall(r'//\s*ok:\s*(.+)', src)]
    C = P['comps']; M = C[str(P['main'])]; w, h, dur = M['w'], M['h'], M['dur']; short = min(w, h)
    def add(L, m):
        if not any(o in m for o in ok) and m not in L: L.append(m)
    for m in mo.STORY: add(W, m)
    for m in P['log']: add(E, 'log: ' + str(m))
    BLIND = {'ADBE Radial Blur': 'radialblur', 'CC Light Sweep': 'sweep', 'ADBE Bevel Alpha': 'bevel', 'ADBE Optics Compensation': 'lens', 'ADBE Tile': 'tile', 'ADBE Geometry2': 'move', 'ADBE Fractal Noise': 'fractal'}
    for c in C.values():
        for L in c['layers']:
            for e in L['p'].get('ADBE Effect Parade', {}).get('list', []):
                if e['mn'] in BLIND: add(W, f'the preview does not show the effect "{BLIND[e["mn"]]}" (layer "{L["name"]}"): only After Effects draws it')
    # ---------------- options the engine does not know (a typing mistake is silent in JavaScript)
    H = Path(__file__).resolve().parent.parent / 'engine'; know = set(re.findall(r'\w+', (H / 'mg.jsx').read_text() + (H / 'moves.jsx').read_text() + (H / 'stage.jsx').read_text() + (H / 'director.jsx').read_text())); bare = re.sub(r"'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"", "''", re.sub(r'/\*.*?\*/|//[^\n]*', '', src, flags=re.S))
    roles = set(re.findall(r'(\w+)\s*:', ' '.join(re.findall(r'\bvar \w+ = \{([^}]*)\}', bare)))) | set(re.findall(r'(\w+)\s*:', ' '.join(re.findall(r'fonts\s*:\s*\{([^}]*)\}', bare))))
    for k in sorted(set(re.findall(r'[{,]\s*([A-Za-z_]\w*)\s*:', bare))):
        if k not in know and k not in roles and not re.search(r'[.]' + k + r'\b', bare): add(E, f'unknown option "{k}" in film.jsx: the engine ignores it. Check the spelling in references/engine.md')
    # ---------------- keys
    fonts = set()
    for c in C.values():
        for L in c['layers']:
            if L['kind'] == 'audio' or (L['src'] and 'foot' in (L['src'] or {}) and P['footage'][str(L['src']['foot'])]['audio']): continue
            for mn, p in props(dict(kids=L['p'])):
                K = p['keys']
                for a, b in zip(K, K[1:]):
                    if a[1] == b[1] or a[3] == 'H': continue
                    if (a[3] == 'L' or b[2] == 'L') and b[0] - a[0] > 2.5 / c['fps']: add(E, f'not eased: {c["name"]} / {L["name"]} / {mn} at {a[0]:.2f}s. Use MG.keys or .anim, they set real speed curves'); break
                    if mn in ('ADBE Position', 'ADBE Anchor Point') and isinstance(a[1], list) and a[5] and b[4] and abs(a[5] - 30) < .5 and abs(b[4] - 30) < .5 and b[0] - a[0] < .6 and math.dist(a[1][:2], b[1][:2]) > .25 * w and L['kind'] != 'null': add(W, f'constant speed on a big fast move: {c["name"]} / {L["name"]} at {a[0]:.2f}s. "drift" is only for slow creep; use "io" or "out"')
            if L['kind'] == 'shape':
                g = (L['p'].get('ADBE Root Vectors Group') or {}).get('list') or []
                if len(g) == 1 and not list(props(dict(kids=L['p']))) and L['par'] is None and L['matte'] is None and L['on']:
                    v = g[0]['kids']['ADBE Vectors Group']['list']; pa = [q for q in v if q['mn'] == 'ADBE Vector Shape - Group']; re_ = [q for q in v if q['mn'] == 'ADBE Vector Shape - Rect']
                    if pa and len(pa) == 1 and not any(q['mn'] == 'ADBE Vector Graphic - Fill' for q in v):
                        s = pa[0]['kids']['ADBE Vector Shape'].get('v'); 
                        if s and not s['closed'] and len(s['vertices']) == 2: add(E, f'unnecessary line: "{L["name"]}" in {c["name"]} never moves and points at nothing. Remove it')
                    if re_:
                        s = re_[0]['kids']['ADBE Vector Rect Size'].get('v')
                        if s and min(s) < .012 * short and max(s) > 8 * min(s): add(E, f'unnecessary line: "{L["name"]}" in {c["name"]}. Separate things with space, not with rules')
            if L['kind'] == 'text':
                d = L['p']['ADBE Text Properties']['kids']['ADBE Text Document']; D = d['v'] if 'v' in d else d['k'][0][1]; s = D['text']; fonts.add(D['font'].split('-')[0])
                if EMOJI.search(s): add(E, f'emoji in text "{s}": draw it (svg.py) or leave it out')
                if re.fullmatch(r'\s*0\d[.)]?\s*', s): add(E, f'numbering "{s}": remove it')
                if s.strip() and not re.search(r'[^\W_]', s) and L['on'] and s.strip() not in '?!&%': add(E, f'decoration made of characters "{s}": remove it')
    if len(fonts) > 4: add(W, f'{len(fonts)} type families: {", ".join(sorted(fonts))}. Two or three are enough')
    # ---------------- text on the screen, every 0.1 s
    fw = mo.renderer(film, P, 1, 1); step = .1; R = {}; words = {}; import skia as sk
    def seen(L, t):
        o = fw.tr(L, 'ADBE Opacity', t) / 100
        if L['kind'] == 'text':
            d = fw.v(L['p']['ADBE Text Properties']['kids']['ADBE Text Document'], t); n = max(1, len(d['text'].split())); by = {1: len(d['text']), 2: len(re.sub(r'\s', '', d['text'])), 3: n, 4: d['text'].count('\r') + 1}
            for S, pr in fw.animators(L, t):
                if pr.get('ADBE Text Opacity', 100) < 50 and S: k = [sum(fw.amount(q, i, by[q['by']]) for q in S) for i in range(by[S[0]['by']])]; o *= 1 - float(np.clip(np.mean(k or [0]), 0, 1))
        return o
    def walk(cid, t, A, op, deep, path):
        c = C[str(cid)]; cam = fw.cam(c, t); top = None
        for L in c['layers']:
            if not L['on'] or not (L['in'] <= t + 1e-6 < L['out']) or L['kind'] in ('null', 'camera', 'audio', 'light') or L['name'].startswith(('side ', 'shadow of ', 'micro')): continue
            sub = L['src'] and 'comp' in L['src']
            if not sub and L['kind'] != 'text': continue
            if deep == 0 and sub:
                if top is not None: continue
                top = L
            o = op * seen(L, t); 
            if o < .02: continue
            m = A @ fw.screen(c, L, t, cam)[0]
            if sub:
                if L['w'] >= 0: walk(L['src']['comp'], t - L['start'], m, o, deep + 1, path + (L['i'],))
                continue
            d = fw.v(L['p']['ADBE Text Properties']['kids']['ADBE Text Document'], t); z = d['fontSize']; f = sk.Font(fw.face(d['font']), z); ls = d['text'].replace('\x03', '\r').split('\r'); lead = z * 1.2 if d['autoLeading'] else d['leading']; B = []
            pth = fw.v(L['p']['ADBE Text Properties']['kids']['ADBE Text Path Options']['kids']['ADBE Text Path'], t)
            for i, s in enumerate(ls):
                if not s.strip(): continue
                sh = fw.shape(d['font'], s); ww = (sh[-1][1] + sh[-1][3]) * z + d['tracking'] / 1000 * z * len(s); x0 = {7413: 0, 7414: -ww, 7415: -ww / 2}[d['justification']]; q = m @ np.array([[x0, x0 + ww, x0 + ww, x0], [i * lead - z * .7] * 2 + [i * lead + z * .05] * 2, [1, 1, 1, 1.]]); q = q[:2] / q[2]; B.append((q[0].min(), q[1].min(), q[0].max(), q[1].max()))
            if not B: continue
            q = m @ np.array([[0, 0], [0, -z], [1, 1.]]); q = q[:2] / q[2]; key = (path, cid, L['i']); R.setdefault(key, []).append(dict(t=T, o=o, z=float(math.dist(q[:, 0], q[:, 1])), B=B, s=d['text'].replace('\r', ' ').strip(), sc=c['name'], c=d['fillColor'], path=bool(pth), ls=len(ls)))
    for i in range(int(dur / step)): T = round(i * step + .02, 3); walk(P['main'], T, np.eye(3), 1., 0, ())
    # last word a text shows (digit strips, repeated copies) is not judged for reading
    contrast = []; rows = {}
    for key, V in R.items():
        s = V[0]['s']; n = len(s.split()); name = f'"{s[:34]}" ({V[0]["sc"]})'; ghost = 'ghost' in name or P['comps'][str(key[1])]['layers'][key[2]]['name'].startswith('back ') or max(v['o'] for v in V) < .75 or V[0]['ls'] > 4 or re.fullmatch(r'[\d ]+', s)
        full = []; rest = []
        for a, b in zip(V, V[1:] + V[-1:]):
            u = (min(x[0] for x in a['B']), min(x[1] for x in a['B']), max(x[2] for x in a['B']), max(x[3] for x in a['B'])); v = (min(x[0] for x in b['B']), min(x[1] for x in b['B']), max(x[2] for x in b['B']), max(x[3] for x in b['B']))
            a['u'] = u; inside = u[0] >= -.004 * w and u[2] <= 1.004 * w and u[1] >= 0 and u[3] <= h; a['in'] = inside; still = max(abs(p - q) for p, q in zip(u, v)) < .012 * w; a['rest'] = still and a['o'] > .8
            vis = (min(w, u[2]) - max(0, u[0])) * (min(h, u[3]) - max(0, u[1])) / max(1, (u[2] - u[0]) * (u[3] - u[1])) if u[2] > 0 and u[0] < w and u[3] > 0 and u[1] < h else 0
            if a['o'] > .8 and vis > .75: full.append(a['t'])
            if a['rest'] and inside: rest.append(a)
            if a['rest'] and vis > .5: rows.setdefault(a['t'], []).append((key, a, s, n, ghost))
        deep = len(key[0]) > 1                                          # text on a prop (a poster, a screen) is part of a picture
        if ghost: continue
        seenmax = [a for a in V if a['o'] > .8 and a['u'][2] > 0 and a['u'][0] < w and a['u'][3] > 0 and a['u'][1] < h]
        if not seenmax: continue
        z = max(a['z'] for a in seenmax) / short
        if z < .024: add(E, f'text too small: {name} is {z * short:.0f}px of {short}. Nobody reads it on a phone; make it 2x or remove it')
        elif z < .036 and not deep: add(W, f'small text: {name} is {z * short:.0f}px of {short}')
        if deep: continue
        if not rest and len(seenmax) > 5 and not V[0]['path']: add(W, f'never complete in the frame at rest: {name}, {seenmax[0]["t"]:.1f}-{seenmax[-1]["t"]:.1f}s')
        if rest:
            m = min(min(a['u'][0], w - a['u'][2]) for a in rest) / w; a = min(rest, key=lambda a: min(a['u'][0], w - a['u'][2]))
            if m < .022 and n * a['z'] > 0 and (a['u'][2] - a['u'][0]) < .97 * w: add(W, f'too close to the edge: {name} at {a["t"]:.1f}s ({m * 100:.1f}% margin, use 5% or more)')
            if len(full) * step < .12 * n + .1: add(W, f'too short to read: {name}, {n} words, readable for {len(full) * step:.1f}s')
            contrast.append((rest[len(rest) // 2], name))
    over = {}
    for t, Q in rows.items():
        k = sum(q[3] for q in Q if not q[4] and len(q[0][0]) < 2)
        if k > 22: words.setdefault('w', []).append(t)
        for i in range(len(Q)):
            for j in range(i + 1, len(Q)):
                a, b = Q[i], Q[j]
                if a[4] or b[4] or a[2] == b[2] or a[0][0][:1] != b[0][0][:1] or len(a[0][0]) > 1 or len(b[0][0]) > 1: continue
                for x in a[1]['B']:
                    for y in b[1]['B']:
                        iw = min(x[2], y[2]) - max(x[0], y[0]); ih = min(x[3], y[3]) - max(x[1], y[1])
                        if iw > 0 and ih > 0 and iw * ih > .1 * min((x[2] - x[0]) * (x[3] - x[1]), (y[2] - y[0]) * (y[3] - y[1])): over.setdefault((a[2][:30], b[2][:30]), []).append(t)
    for (a, b), t in over.items():
        if len(t) > 2: add(W, f'text on text: "{a}" and "{b}" at {t[0]:.1f}-{t[-1]:.1f}s')
    for a, b in spans(sorted(words.get('w', [])), step): add(W, f'more than 22 words on screen at {a:.1f}-{b:.1f}s')
    if not fast:
        # ---------------- the pictures
        lo = mo.renderer(film, P, 200 / max(w, h) if w > h else 130 / w, 1); last = None; dead, empty, F = [], [], []
        for i in range(int(dur * 10)):
            t = i / 10; im = np.asarray(mo.png(lo.frame(t)), np.float32); g = im.mean(2); F.append(g.mean())
            if np.abs(im - np.median(im, axis=(0, 1))).max(2).__gt__(26).mean() < .002: empty.append(t)
            if last is not None and np.abs(im - last).mean() < .035: dead.append(t)
            last = im
        for a, b in spans(dead, .1):
            if b - a > 1.2: add(W if b - a < 2.5 or b > dur - .3 else E, f'nothing moves at {a:.1f}-{b:.1f}s. Keep a slow camera creep')
        for a, b in spans(empty, .1):
            if a == 0: add(W, f'the first frame is empty (until {b:.1f}s). It is also the thumbnail: start inside the action')
            elif b - a >= .35: add(W, f'empty frame at {a:.1f}-{b:.1f}s')
        F = np.array(F)
        d = np.diff(F); fl = [i for i in range(1, len(d)) if d[i] * d[i - 1] < 0 and min(abs(d[i]), abs(d[i - 1])) > 50]
        if any(sum(1 for q in fl if p <= q < p + 10) > 5 for p in fl): add(W, 'more than 3 strong flashes in one second: unsafe for photosensitive viewers')
        mid = mo.renderer(film, P, 540 / max(w, h), 1); cache = {}
        for a, name in contrast:
            t = a['t']; im = cache.get(t)
            if im is None: im = cache[t] = np.asarray(mo.png(mid.frame(t)), float) / 255
            k = im.shape[1] / w; u = [int(v * k) for v in a['u']]; p = 5; y0, y1, x0, x1 = max(0, u[1] - p), min(im.shape[0], u[3] + p), max(0, u[0] - p), min(im.shape[1], u[2] + p); q = im[y0:y1, x0:x1]
            if q.size < 60: continue
            ring = np.concatenate([q[:3].reshape(-1, 3), q[-3:].reshape(-1, 3), q[:, :3].reshape(-1, 3), q[:, -3:].reshape(-1, 3)]); b = lum(np.median(ring, 0)); c = max((lum(np.percentile(q.reshape(-1, 3), pc, axis=0)) for pc in (1, 99)), key=lambda v: abs(v - b)); r = (max(b, c) + .05) / (min(b, c) + .05)
            if r < 2.4: add(W, f'weak contrast: {name} at {t:.1f}s ({r:.1f}:1)')
        # ---- space: is every thing placed where a designer put it
        import layout
        for lv, msg in layout.audit(film, P, mo, fast=fast):
            add(E if lv == 'E' else W, msg)
        n, pk = mo.mix(P, film, film / '.work' / 'mix.wav')
        if not n: add(W, 'no sound: add music and effects (sound.py)')
        elif pk > 1.0: add(W, f'the sound clips (peak {pk:.2f}). Lower the music or the loudest effect by {20 * math.log10(pk) + .5:.0f} dB')
    if (film / 'film.json').exists():       # the shots divide the frame themselves: their overlaps are drawn on purpose. What stays is what only the story can solve
        made = re.compile(r'^(off-centre|no air|two blocks|small text|more than 22|never complete|constant speed|inside the unsafe)'); on_purpose = re.compile(r'^(text on text|words collide|too short to read)'); st = [q['shot'] for q in json.loads((film / 'film.json').read_text('utf-8'))['scenes']]; T = [q['dur'] for q in json.loads(re.search(r'var SPEC = (\{.*?\n\});', src, re.S)[1])['scenes']]; ends = np.cumsum(T)
        def shot(m): t = re.search(r' at (\d+\.\d)', m); n = re.search(r'\((\d+) \w+\)', m); return st[int(n[1]) - 1] if n else st[min(len(st) - 1, int(np.searchsorted(ends, float(t[1]) + .05)))] if t else ''
        W = [m for m in W if not made.match(m) and not (on_purpose.match(m) and shot(m) in ('unpack', 'behind', 'swarm', 'app', 'leader', 'press', 'split', 'timeline', 'compare', 'prompt', 'code'))]
    print(f'{film.name}: {res["comps"]} compositions, {res["layers"]} layers, {dur:g} s'); [print('ERROR', m) for m in E]; [print('WARN ', m) for m in W]; print('CHECK FAILED' if E else 'CHECK OK' + (f' ({len(W)} to look at)' if W else '')); return E, W, P
