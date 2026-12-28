#!/usr/bin/env python3
"""Reverse-engineers a reference: what moves, when, how fast, in which colours. Numbers, not impressions.
  study.py <video | folder of frames | url> <out dir> [--fps 24] [--max 90]
Writes  report.md (read it first)   study.json   world.json (a draft world with its colours and its camera)
        overview.jpg (the whole film)   shot_NN.jpg (12 frames of every shot)   cut_NN.jpg (every frame around every change)
Then fill the worksheet in references/fresh.md while you LOOK at the pictures: the numbers say when, only your eyes say why."""
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw
W, H = 480, 270
def load(src, fps, mx):
    p = Path(src)
    if re.match(r'https?://', src):
        d = tempfile.mkdtemp(); subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '-U', 'yt-dlp'], check=True); r = subprocess.run([sys.executable, '-m', 'yt_dlp', '-f', 'bv*[height<=720]/b', '-o', d + '/v.%(ext)s', src]); f = list(Path(d).glob('v.*'))
        if r.returncode or not f: sys.exit('The site does not give the video. Ask the user for the file or for its frames in a folder.')
        p = f[0]
    if p.is_dir():
        F = sorted(x for x in p.rglob('*') if x.suffix.lower() in ('.jpg', '.png', '.jpeg', '.webp')); F = F[:int(mx * fps)]
        if len(F) < 3: sys.exit(f'{p}: no frames in it')
        a = cv2.imread(str(F[0])); return [cv2.imread(str(f), cv2.IMREAD_REDUCED_COLOR_2) for f in F], fps, a.shape[1::-1]
    c = cv2.VideoCapture(str(p)); real = c.get(cv2.CAP_PROP_FPS) or 24; out = []; size = (int(c.get(3)), int(c.get(4)))
    while len(out) < mx * real:
        ok, f = c.read()
        if not ok: break
        out.append(cv2.resize(f, None, fx=min(1, 960 / f.shape[1]), fy=min(1, 960 / f.shape[1]), interpolation=cv2.INTER_AREA))
    if not out: sys.exit(f'cannot read {src}')
    return out, real, size
def camera(a, b):
    p = cv2.goodFeaturesToTrack(a, 300, .01, 6)
    if p is None or len(p) < 12: return None
    q, st, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, winSize=(31, 31), maxLevel=4); m = st.ravel() == 1
    if m.sum() < 10: return None
    M, inl = cv2.estimateAffinePartial2D(p[m], q[m], ransacReprojThreshold=2)
    if M is None or inl.mean() < .3: return None
    h, w = a.shape; c = M @ np.array([w / 2, h / 2, 1.]); return float(np.hypot(M[0, 0], M[1, 0])), float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), float((c[0] - w / 2) / w), float((c[1] - h / 2) / h)
def palette(X, k=6):
    X = np.float32(X.reshape(-1, 3)); X = X[np.random.RandomState(1).choice(len(X), min(len(X), 24000), False)]; L = cv2.cvtColor((X[None] / 255), cv2.COLOR_BGR2LAB)[0]; _, lab, ce = cv2.kmeans(L, k, None, (3, 30, .5), 3, cv2.KMEANS_PP_CENTERS); n = np.bincount(lab.ravel(), minlength=k) / len(L); C = cv2.cvtColor(ce[None], cv2.COLOR_LAB2RGB)[0]
    return [dict(hex='#%02x%02x%02x' % tuple(int(np.clip(v, 0, 1) * 255 + .5) for v in C[i]), share=round(float(n[i]), 3), light=round(float(ce[i][0])), chroma=round(float(np.hypot(*ce[i][1:])))) for i in np.argsort(-n)]
def grid(F, T, cols, w, out, mark=None):
    h = int(F[0].shape[0] * w / F[0].shape[1]); S = Image.new('RGB', (cols * (w + 4), -(-len(F) // cols) * (h + 16)), '#222'); d = ImageDraw.Draw(S)
    for i, f in enumerate(F): x, y = i % cols * (w + 4), i // cols * (h + 16); d.text((x + 3, y + 2), T[i], fill='#ffe45c' if not mark or not mark[i] else '#ff5a5a'); S.paste(Image.fromarray(cv2.cvtColor(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)), (x, y + 14))
    S.save(out, quality=84)
def run(src, out, fps=24, mx=90):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); F, fps, size = load(src, fps, mx); n = len(F); hh = max(120, int(W * F[0].shape[0] / F[0].shape[1])); s = [cv2.resize(f, (W, hh), interpolation=cv2.INTER_AREA) for f in F]; g = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in s]
    d = np.array([0.] + [float(np.abs(s[i].astype(np.int16) - s[i - 1]).mean()) for i in range(1, n)]); sm = [cv2.resize(f, (64, 36)).astype(np.float32) for f in s]; hist = [cv2.calcHist([cv2.cvtColor(f, cv2.COLOR_BGR2HSV)], [0, 1, 2], None, [12, 4, 4], [0, 180, 0, 256, 0, 256]).ravel() for f in s]; hist = [h / h.sum() for h in hist]
    # a change: the picture before and the picture after have little in common
    k = max(3, int(fps * .17)); far = np.array([np.abs(hist[max(0, i - k)] - hist[min(n - 1, i + k)]).sum() / 2 for i in range(n)]); cuts = []
    for i in range(k, n - k):
        if far[i] > .42 and far[i] == far[max(0, i - k * 2):i + k * 2].max():
            j = max(1, i - k) + int(np.argmax(d[max(1, i - k):i + k + 1]))
            if not cuts or j - cuts[-1] > fps * .4: cuts.append(j)
    B = [0] + cuts + [n]; cam = [None] + [camera(g[i - 1], g[i]) for i in range(1, n)]; blur = np.array([cv2.Laplacian(x, cv2.CV_32F).var() for x in g]); lum = np.array([x.mean() for x in g]); shots = []; bursts = []; prof = []
    for a, b in zip(B, B[1:]):          # strikes: a frame that moves far more than the ones before it
        for i in range(a + 2, b - 5):
            base = np.median(d[max(a + 1, i - 4):i]) if i > a + 1 else d[i]
            if d[i] > max(3., 2.4 * base) and d[i] >= d[i + 1] * 1.12 and (not bursts or i - bursts[-1] > fps * .25):
                e = i + 1
                while e < min(b, i + int(fps * .9)) and d[e] > .12 * d[i]: e += 1
                c = np.cumsum(d[i:e] - min(d[i:e])); bursts.append(i)
                if len(c) > 4 and c[-1] > 0: prof.append((c[0] / c[-1], int(np.argmax(c >= .9 * c[-1])) / fps, (e - i) / fps))
    for i, (a, b) in enumerate(zip(B, B[1:])):
        q = [c for c in cam[a + 1:b] if c]; z = float(np.prod([c[0] for c in q])) if q else 1.; r = sum(c[1] for c in q); x = sum(c[2] for c in q); y = sum(c[3] for c in q); still = float((d[a + 1:b] < .5).mean()) if b - a > 1 else 0; mid = F[a + (b - a) * 2 // 3]
        shots.append(dict(n=i + 1, start=round(a / fps, 2), dur=round((b - a) / fps, 2), zoom=round(z, 2), turn=round(r, 1), pan=[round(x, 2), round(y, 2)], strikes=[round((j - a) / fps, 2) for j in bursts if a <= j < b], still=round(still, 2), colours=[p['hex'] for p in palette(cv2.resize(mid, (160, 90)), 4)]))
    kinds = []
    for j in cuts:
        w = range(max(1, j - k), min(n, j + k + 1)); fl = lum[list(w)].max() - np.median(lum[max(0, j - 14):j + 14]); inv = sum(d[i] > 38 for i in w); soft = blur[list(w)].min() / (np.median(blur[max(0, j - 16):j + 16]) + 1e-6); lead = d[max(1, j - 6):j - 1].mean() / (d[max(1, j - 16):max(2, j - 8)].mean() + .3); kinds.append('impact frames' if inv >= 3 else 'flash' if fl > 45 else 'whip / blur' if soft < .22 else 'accelerates into it' if lead > 2.2 else 'carried move' if d[j] < 22 else 'hard cut')
    ps = palette(np.concatenate([cv2.resize(F[i], (96, 54)) for i in range(0, n, max(1, n // 60))]), 9); by = sorted(ps, key=lambda p: -p['share']); bg = by[0]; col = sorted(ps, key=lambda p: -p['chroma'] * (1 + min(.1, p['share']) * 4)); lt = max(ps, key=lambda p: p['light']); dk = min(ps, key=lambda p: p['light']); ac = [p for p in col if p['chroma'] > 24] or [dk]; far2 = lambda p, L: min(abs(int(p['hex'][i:i + 2], 16) - int(q['hex'][i:i + 2], 16)) for q in L for i in (1, 3, 5)) if False else min(sum(abs(int(p['hex'][i:i + 2], 16) - int(q['hex'][i:i + 2], 16)) for i in (1, 3, 5)) for q in L)
    pick = [ac[0]]
    for p in ac[1:] + by:
        if len(pick) < 4 and far2(p, pick) > 90: pick.append(p)
    while len(pick) < 4: pick.append(pick[-1])
    gap = np.diff([j / fps for j in bursts]); gap = gap[(gap > .3) & (gap < 1.6)]; beat = float(np.median(gap)) if len(gap) else 1.; first = float(np.median([p[0] for p in prof])) if prof else 0; t90 = float(np.median([p[1] for p in prof])) if prof else 0; durs = [q['dur'] for q in shots]; style = 'strike' if first > .15 and len(bursts) / (n / fps) > .2 else 'calm'
    zs = [abs(q['zoom'] - 1) for q in shots]; world = dict(about='DRAFT from study.py. Look at overview.jpg and correct every line: colours are roles, not a list', fonts=dict(head='CHOOSE Google font closest to the reference:700', text='CHOOSE:500', mono='JetBrains Mono:500'), color=dict(bg=bg['hex'], paper=lt['hex'], ink=dk['hex'], accent=pick[0]['hex'], accent2=pick[1]['hex'], lead=pick[2]['hex'], soft=pick[3]['hex'], shade=dk['hex']), type=dict(reveal='CHOOSE cool|mask|stamp|soft|type', track=-25, lead=1.02), camera=dict(style=style, zoom=round(float(np.clip(np.median(zs), .06, .4)), 2), rot=round(float(np.clip(np.median([abs(q['turn']) for q in shots]), 0, 6)), 1), drift=.018, beat=round(beat, 2), settle=round(float(np.clip(t90 * 1.4, .45, .95)), 2)), finish=dict(halftone=0, leak=0, dust=0, vignette=14, grain=3, shadow=.3), enter='CHOOSE cut|zoom|push|page|iris|tear|settle')
    json.dump(dict(source=str(src), size=size, fps=fps, seconds=round(n / fps, 2), shots=shots, changes=[dict(t=round(j / fps, 2), looks_like=kd) for j, kd in zip(cuts, kinds)], strikes=[round(j / fps, 2) for j in bursts], move=dict(share_in_first_frame=round(first, 2), seconds_to_90=round(t90, 2)), palette=ps, energy=[round(float(v), 1) for v in d]), open(out / 'study.json', 'w'), indent=1); json.dump(world, open(out / 'world.json', 'w'), indent=1)
    step = max(1, n // 48); I = list(range(0, n, step))[:54]; grid([F[i] for i in I], [f'{i / fps:.2f}s' for i in I], 6, 300, out / 'overview.jpg')
    for q, (a, b) in zip(shots[:24], zip(B, B[1:])): I = [a + int((b - a - 1) * i / 11) for i in range(12)]; grid([F[i] for i in I], [f'{i / fps:.2f}s' for i in I], 4, 440, out / f'shot_{q["n"]:02d}.jpg')
    for c, j in enumerate(cuts[:23]): I = [i for i in range(j - 7, j + 9) if 0 <= i < n]; grid([F[i] for i in I], [f'{i / fps:.3f}s' for i in I], 4, 400, out / f'cut_{c + 1:02d}.jpg', [i >= j for i in I])
    R = [f'# Study of {Path(str(src)).name}', '', f'{size[0]}x{size[1]}, {fps:g} fps, {n / fps:.1f} s, {len(shots)} shots, {len(cuts)} changes', '', '## How it moves', '', f'- In a move, **{first * 100:.0f}% happens in the first frame**; 90% is over after {t90:.2f} s. ' + ('That is a strike and a settle: camera style `strike`.' if style == 'strike' else 'That is an even, calm move: camera style `calm`.'), f'- Something strikes every **{beat:.2f} s** (median). Music near {60 / beat:.0f} or {120 / beat:.0f} BPM would sit on it.', f'- Shots last {min(durs):.1f} to {max(durs):.1f} s, median {np.median(durs):.1f} s.', f'- {np.mean(d < .5) * 100:.0f}% of the frames are nearly still.', '', '## Shots', '', '| n | start | length | camera zoom | turn | strikes at | main colours |', '|---|---|---|---|---|---|---|'] + [f'| {q["n"]} | {q["start"]} | {q["dur"]} | x{q["zoom"]} | {q["turn"]} deg | {", ".join(map(str, q["strikes"])) or "-"} | {" ".join(q["colours"])} |' for q in shots] + ['', '## Changes', '', '| at | looks like |', '|---|---|'] + [f'| {j / fps:.2f} | {kd} |' for j, kd in zip(cuts, kinds)] + ['', '## Colours', ''] + [f'- `{p["hex"]}` {p["share"] * 100:.0f}% of the picture, lightness {p["light"]}, strength {p["chroma"]}' for p in ps] + ['', 'A long shot in this list can hide several scenes joined by a camera move: check overview.jpg.', 'Next: references/fresh.md']
    (out / 'report.md').write_text('\n'.join(R)); print('\n'.join(R[:12])); print(f'read {out}/report.md, then look at overview.jpg and every cut_NN.jpg')
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('src'); p.add_argument('out'); p.add_argument('--fps', type=float, default=24); p.add_argument('--max', type=float, default=90); a = p.parse_args(); run(a.src, a.out, a.fps, a.max)
