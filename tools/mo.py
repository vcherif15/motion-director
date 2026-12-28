#!/usr/bin/env python3
"""mo.py: every command for one film folder. In this order:
  doctor                                  is everything installed? installs what is missing
  shots                                   every shot, what it needs, how long it works; changes of scene; worlds
  new <film> --world wave [--size 1920x1080]    a new film.json to fill   (or --from TEMPLATE to start from a finished film)
  check <film>                            the storyboard, the script, the space, the reading time. ERROR blocks, WARN: look and decide
  sheet <film> [--n 24] [--t0 a --t1 b]   frames side by side: look at them     frame <film> 3.2   one large frame
  cuts <film>                             the frames around every change of scene: look at them
  teaser <film> [--t0 s]                  GATE 1: teaser.mp4, 5 seconds with sound. Send it and STOP
  approve <film> teaser "the user's own words"
  preview <film>                          GATE 2: preview.mp4, the whole film. Send it and STOP
  approve <film> film "the user's own words"
  pack <film> [--out x.zip]               the ZIP for After Effects: BUILD.jsx + assets + fonts + preview + README
  status <film>                           where this film stands and what comes next
  font <film> "Inter:700" ...             font files + their PostScript names     layout <film> [--t 3.2]   space audit, --t draws the boxes"""
import argparse, json, os, re, shutil, subprocess, sys, wave, zipfile, math
from pathlib import Path
H = Path(__file__).resolve().parent; ROOT = H.parent; sys.path.insert(0, str(H))
def need(*mods):
    m = [p for i, p in mods if __import__('importlib').util.find_spec(i) is None]
    if m: subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *m], check=True)
need(('skia', 'skia-python'), ('uharfbuzz', 'uharfbuzz'), ('fontTools', 'fonttools'), ('numpy', 'numpy'), ('PIL', 'pillow'), ('imageio_ffmpeg', 'imageio-ffmpeg'), ('svgelements', 'svgelements'), ('cv2', 'opencv-python-headless'))
import numpy as np
def node():
    n = shutil.which('node')
    if n: return n
    need(('nodejs_wheel', 'nodejs-wheel-binaries')); import nodejs_wheel; return str(Path(nodejs_wheel.__file__).parent / 'bin' / 'node')
esc = lambda s: re.sub(r'[^\x00-\x7e]', lambda m: ''.join('\\u%04x' % int.from_bytes(m.group().encode('utf-16-be')[i:i + 2], 'big') for i in range(0, len(m.group().encode('utf-16-be')), 2)), s)
J = lambda o: esc(json.dumps(o, ensure_ascii=False, separators=(',', ':')))
def fontfiles(film): return {ps: f for f in sorted((film / 'fonts').glob('*.[to]tf')) for ps in [psname(f)]}
def usedfonts(film): s = (film / 'film.jsx').read_text('utf-8'); return {ps: f for ps, f in fontfiles(film).items() if ps in s}
def psname(f):
    from fontTools.ttLib import TTFont
    t = TTFont(f, lazy=True); return t['name'].getDebugName(6)
def getfont(film, spec):
    import urllib.request, urllib.parse
    d = film / 'fonts'; d.mkdir(exist_ok=True)
    if Path(spec).suffix.lower() in ('.ttf', '.otf'): dst = d / Path(spec).name; shutil.copy(spec, dst); return dst
    fam, _, w = spec.partition(':'); it = w.endswith('i'); w = w.rstrip('i') or '400'; f = d / (re.sub(r'\W+', '-', f"{fam}-{w}{'i' if it else ''}") + '.ttf')
    if f.exists(): return f
    q = fam.replace(' ', '+') + (f':ital,wght@1,{w}' if it else f':wght@{w}'); err = None
    for u in (q, fam.replace(' ', '+') if w == '400' and not it else None):
        if not u: continue
        try:
            css = urllib.request.urlopen('https://fonts.googleapis.com/css2?family=' + urllib.parse.quote(u, safe='+:,@'), timeout=30).read().decode(); f.write_bytes(urllib.request.urlopen(re.search(r'url\((https://[^)]+\.ttf)\)', css).group(1), timeout=60).read()); return f
        except Exception as e: err = e
    sys.exit(f"font '{spec}' not available ({err})")
def metrics(film, text):
    import uharfbuzz as hb; from fontTools.ttLib import TTFont
    ch = sorted(set(text) | set(map(chr, range(32, 127)))); ch = [c for c in ch if c >= ' ']; ar = re.compile('[\u0590-\u08ff\ufb1d-\ufefc]'); out, strs = {}, {}; lines = {l for s in re.findall(r"'((?:[^'\\\n]|\\.)*)'|\"((?:[^\"\\\n]|\\.)*)\"", text) for x in s if x and ar.search(x) for l in re.split(r'\\n|\n', x)}; lines |= {w for l in lines for w in l.split()}
    for l in list(lines): W = l.split(); lines |= {' '.join(W[i:j]) for i in range(len(W)) for j in range(i + 1, len(W) + 1)}
    for ps, f in fontfiles(film).items():
        face = hb.Face(hb.Blob.from_file_path(str(f))); font = hb.Font(face); t = TTFont(f, lazy=True); cm = t.getBestCmap(); gs = t.getGlyphSet(); adv, box, kern = {}, {}, {}
        def w(s):
            b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(font, b, {'liga': False}); return sum(p.x_advance for p in b.glyph_positions)
        for c in ch:
            if ord(c) not in cm: continue
            adv[c] = w(c); g = font.get_glyph_extents(font.get_nominal_glyph(ord(c)))
            if g and g.height: box[c] = [g.x_bearing, g.y_bearing + g.height, g.x_bearing + g.width, g.y_bearing]
        L = [c for c in ch if c in adv and c != ' ']
        for a in L:
            for b in L:
                k = w(a + b) - adv[a] - adv[b]
                if k: kern[a + b] = k
        for l in lines: strs[f'{ps}|{l}'] = w(l)
        out[ps] = dict(upm=face.upem, adv=adv, box=box, kern=kern)
    return out, strs
def media(film):
    from PIL import Image; M = {}
    for f in (film / 'assets').rglob('*'):
        e = f.suffix.lower(); k = str(f.resolve())
        if e in ('.png', '.jpg', '.jpeg'):
            with Image.open(f) as im: M[k] = dict(w=im.width, h=im.height)
            m = re.match(r'(.*?)(\d+)(\.\w+)$', f.name)
            if m: S = sorted(x.name for x in f.parent.glob('*' + e) if re.match(re.escape(m[1]) + r'\d+' + re.escape(m[3]) + '$', x.name)); M[k]['seq'] = dict(M[k], w=im.width, h=im.height, files=S, fps=30, dur=len(S) / 30); M[k]['seq'].pop('seq', None)
        elif e == '.wav':
            with wave.open(str(f)) as w: M[k] = dict(dur=w.getnframes() / w.getframerate())
        elif e in ('.mp4', '.mov', '.mp3'):
            from render import ffmpeg
            s = subprocess.run([ffmpeg(), '-i', str(f)], capture_output=True, text=True).stderr; d = re.search(r'Duration: (\d+):(\d+):([\d.]+)', s); z = re.search(r'Video:.*? (\d{2,5})x(\d{2,5})', s); r = re.search(r'([\d.]+) fps', s); M[k] = dict(dur=int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]), w=int(z[1]) if z else 0, h=int(z[2]) if z else 0, fps=float(r[1]) if r else 30)
    return M
def peaks(film):
    P = {}
    for f in (film / 'assets' / 'sound').glob('*.wav'):
        with wave.open(str(f)) as w:
            if w.getnframes() / w.getframerate() > 4: continue
            x = np.abs(np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(float)); x = x.reshape(-1, w.getnchannels()).max(1); n = 480; e = x[:len(x) // n * n].reshape(-1, n).max(1); P[f.name] = round(float(np.argmax(e)) * n / w.getframerate(), 3)
    return P
def build(film, strict=True, widths=None):
    src = (film / 'film.jsx').read_text('utf-8'); art = json.loads((film / 'art.json').read_text()) if (film / 'art.json').exists() else {}; voice = json.loads((film / 'voice.json').read_text()) if (film / 'voice.json').exists() else []
    parts = [(ROOT / 'engine' / 'mg.jsx').read_text(), (ROOT / 'engine' / 'moves.jsx').read_text(), (ROOT / 'engine' / 'stage.jsx').read_text(), (ROOT / 'engine' / 'director.jsx').read_text(), f'MG.strict = {"true" if strict else "false"};\nMG.ART = {J(art)};\nMG.VOICE = {J(voice)};\nMG.PEAK = {J(peaks(film))};\nMG.FONTFILES = {J([[ps, f.name] for ps, f in usedfonts(film).items()])};\nMG.FONTW = {J(widths or {})};\n', 'function FILM_MAIN() {\n' + src + '\n}\n', (ROOT / 'engine' / 'foot.jsx').read_text()]
    return esc('\n'.join(parts)), src
STORY = []
def sim(film, strict=True):
    film = Path(film)
    if (film / 'film.json').exists(): import story; STORY[:] = story.build(film, sys.modules[__name__])
    (film / 'assets').mkdir(exist_ok=True); txt, src = build(film, strict); t = film / '.work'; t.mkdir(exist_ok=True); b = film / 'BUILD.jsx'; b.write_text(txt, 'utf-8')
    F, S = metrics(film, src + json.dumps(json.loads((film / 'voice.json').read_text()), ensure_ascii=False) if (film / 'voice.json').exists() else src); (t / 'meta.json').write_text(json.dumps(dict(fonts=F, strings=S, media=media(film)))); r = subprocess.run([node(), '--max-old-space-size=1400', str(H / 'sim.js'), str(b), str(t / 'meta.json'), str(t / 'project.json')], capture_output=True, text=True); b.unlink(missing_ok=True)
    try: res = json.loads(r.stdout.strip().split('\n')[-1])
    except Exception: res = dict(ok=False, kind='crash', msg=r.stdout[-800:] + r.stderr[-1500:])
    if not res['ok']:
        off = txt[:txt.index('function FILM_MAIN() {')].count('\n') + 1; n = src.count('\n') + 1
        m = re.sub(r'BUILD\.jsx:(\d+)', lambda q: f'film.jsx:{int(q[1]) - off}' if off < int(q[1]) <= off + n else f'engine:{q[1]}', res['msg']); m = re.sub(r'line (\d+):', lambda q: f'film.jsx line {int(q[1]) - off}:' if off < int(q[1]) <= off + n else f'engine line {q[1]}:', m); m = re.sub(r'\((\d+):(\d+)\)', lambda q: f'(film.jsx {int(q[1]) - off}:{q[2]})' if off < int(q[1]) <= off + n else q[0], m); sys.exit(f"SCRIPT ERROR ({res['kind']}): {m[:1500]}")
    return json.loads((t / 'project.json').read_text()), res
def renderer(film, P, k, samples=6):
    from render import Renderer; return Renderer(P, {ps: str(f) for ps, f in fontfiles(Path(film)).items()}, k, samples)
def png(im): import skia; from PIL import Image; return Image.fromarray(im.toarray(colorType=skia.kRGBA_8888_ColorType)).convert('RGB')
def _pics(args):
    film, k, T = args; P = json.loads((Path(film) / '.work' / 'project.json').read_text()); R = renderer(film, P, k); return [np.asarray(png(R.frame(t))) for t in T]
def sheet(film, a):
    from PIL import Image, ImageDraw; from multiprocessing import get_context
    P, _ = sim(film); C = P['comps'][str(P['main'])]; t0 = a.t0 or 0; t1 = a.t1 or C['dur'] - .05; n = a.n; tall = C['h'] > C['w']; cols = min(n, a.cols or (8 if tall else 5)); cw = (1720 // cols - 6) if a.cols else (190 if tall else 330); T = getattr(a, 'T', None) or [round((t0 + (t1 - t0) * i / max(1, n - 1)) * C['fps']) / C['fps'] for i in range(n)]; c = max(1, min(int(os.environ.get('MO_JOBS', 8)), os.cpu_count() or 1, n))
    with get_context('spawn').Pool(c) as pool: Q = pool.map(_pics, [(str(film), cw / C['w'], T[i::c]) for i in range(c)])
    fr = sorted(((t, Image.fromarray(im)) for i in range(c) for t, im in zip(T[i::c], Q[i])), key=lambda q: q[0]); w, h = fr[0][1].size; S = Image.new('RGB', (cols * (w + 6), -(-n // cols) * (h + 20)), '#3a3a3a'); d = ImageDraw.Draw(S)
    for i, (t, im) in enumerate(fr): x, y = i % cols * (w + 6), i // cols * (h + 20); d.text((x + 3, y + 3), f'{t:.2f}s', fill='#ffe45c'); S.paste(im, (x, y + 16))
    out = a.out or str(Path(film) / 'sheet.png'); S.save(out); print(out, S.size)
def mix(P, film, out):
    C = P['comps'][str(P['main'])]; N = int(C['dur'] * 48000); X = np.zeros((N, 2)); n = 0; from render import Renderer; v = Renderer(P, {}).v
    for L in C['layers']:
        if not L['src'] or 'foot' not in L['src'] or not P['footage'][str(L['src']['foot'])]['audio'] or not L['audio']: continue
        with wave.open(P['footage'][str(L['src']['foot'])]['file']) as w: y = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels())[:, :2] / 32768.
        i = int(round(L['start'] * 48000)); j = max(0, -i); i = max(0, i); y = y[j:j + N - i]; p = L['p']['ADBE Audio Group']['kids']['ADBE Audio Levels']
        g = 10 ** (p['v'][0] / 20) if 'v' in p else np.interp(np.arange(len(y)) / 48000 + i / 48000, np.arange(len(p['s'])) / p['f'] + p['a'], [10 ** (s[0] / 20) for s in p['s']])[:, None]; X[i:i + len(y)] += y * g; n += 1
    pk = np.abs(X).max()
    if n: from sound import save; save(out, X / max(1, pk))
    return n, pk
def part(args): 
    film, k, fps, a, b, out, samples = args; from render import ffmpeg; P = json.loads((Path(film) / '.work' / 'project.json').read_text()); R = renderer(film, P, k, samples); p = None
    for i in range(a, b):
        im = R.frame(i / fps); 
        if p is None: p = subprocess.Popen([ffmpeg(), '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{im.width()}x{im.height()}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        import skia; p.stdin.write(im.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    p.stdin.close(); p.wait(); return out
def preview(film, k=.6667, fps=None, out=None, samples=4, t0=0, t1=None):
    from render import ffmpeg; from multiprocessing import get_context
    film = Path(film); P, _ = sim(film); C = P['comps'][str(P['main'])]; fps = fps or min(24, C['fps']); t1 = min(t1 or C['dur'], C['dur']); n0 = int(round(t0 * fps)); n = int(round(t1 * fps)) - n0; c = max(1, min(int(os.environ.get('MO_JOBS', 8)), os.cpu_count() or 1, n)); t = film / '.work'; q = [n0 + n * i // c for i in range(c + 1)]; jobs = [(str(film), k, fps, q[i], q[i + 1], str(t / f'p{i}.mp4'), samples) for i in range(c)]
    with get_context('spawn').Pool(c) as pool: pool.map(part, jobs)
    (t / 'l.txt').write_text(''.join(f"file 'p{i}.mp4'\n" for i in range(c))); out = out or str(film / 'preview.mp4'); na, pk = mix(P, film, t / 'mix.wav'); au = ['-ss', str(t0), '-t', str(t1 - t0), '-i', str(t / 'mix.wav'), '-c:a', 'aac', '-b:a', '160k', '-shortest'] if na else []
    subprocess.run([ffmpeg(), '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(t / 'l.txt'), *au, '-c:v', 'copy', '-movflags', '+faststart', out], check=True); print(out, f'{n} frames, {na} sounds, mix peak {pk:.2f}')
README = """{name}

1. Unzip this whole folder.
2. In After Effects: Edit (or After Effects) > Preferences > Scripting & Expressions > tick
   "Allow Scripts to Write Files and Access Network". One time only. It lets the script install the fonts.
3. File > Scripts > Run Script File... > choose BUILD.jsx from this folder.
4. When it says "The film is ready", the film is open and also in the Render Queue. Press Render.

If the script says a font is not in use: open the "fonts" folder, select all, right-click, Install. Restart After Effects, run BUILD.jsx again.
Keep the folder where it is: the project uses the files in "assets".
{w}x{h}, {fps} fps, {dur} s. After Effects 2020 or newer (2023 or newer recommended). preview.mp4 shows what to expect.
"""
def pack(film, out=None):
    film = Path(film).resolve(); import check; g = gates(film).get('film', {})
    if not g.get('ok'): sys.exit('GATE 2 is closed: the user has not approved the whole film yet. mo.py preview, send it, wait, mo.py approve <film> film "their words".')
    if g['made'] != stamp(film): sys.exit('the film has changed since the user approved it. Render the preview again, send it, wait for the answer.')
    e, w, P = check.run(film)
    if e: sys.exit('not packed: fix the errors above')
    C = P['comps'][str(P['main'])]; W = {f'{a}|{b}': round(d / c, 4) for a, b, c, d in P['widths']}; txt, _ = build(film, False, W)
    if not (film / 'preview.mp4').exists(): preview(film, .6667)
    used = {os.path.relpath(f['file'], film) for f in P['footage'].values()} | {os.path.relpath(os.path.join(os.path.dirname(f['file']), s), film) for f in P['footage'].values() for s in (f['seq'] or [])}
    out = out or str(film.parent / (film.name + '.zip')); n = film.name
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr(f'{n}/BUILD.jsx', txt); z.writestr(f'{n}/README.txt', README.format(name=C['name'], **{k: C[k] for k in ('w', 'h', 'fps', 'dur')})); z.write(film / 'preview.mp4', f'{n}/preview.mp4')
        for u in sorted(used): z.write(film / u, f'{n}/{u}')
        for f in usedfonts(film).values(): z.write(f, f'{n}/fonts/{f.name}')
    # run the packed copy itself, unpacked somewhere else
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        zipfile.ZipFile(out).extractall(d); q = Path(d) / n; m = json.loads((film / '.work' / 'meta.json').read_text()); m['media'] = media(q); (Path(d) / 'm.json').write_text(json.dumps(m)); r = subprocess.run([node(), str(H / 'sim.js'), str(q / 'BUILD.jsx'), str(Path(d) / 'm.json'), str(Path(d) / 'p.json')], capture_output=True, text=True); s = json.loads(r.stdout.strip().split('\n')[-1])
        if not s['ok'] or s['log'] or not any('ready' in a for a in s['alerts']): sys.exit(f'the packed script fails: {s}')
    print(f'PACKED {out} ({os.path.getsize(out) / 1e6:.1f} MB), and the script inside it ran clean.')
# ---------- gates: the user sees 5 seconds, then the film, then gets the project
import hashlib, time as _time
def stamp(film):
    f = Path(film); h = hashlib.md5()
    for n in ('film.json', 'shots.jsx') if (f / 'film.json').exists() else ('film.jsx',):
        if (f / n).exists(): h.update((f / n).read_bytes())
    for a in sorted((f / 'assets').rglob('*')):
        if a.is_file() and 'lib' not in a.parts and a.suffix != '.wav': h.update(f'{a.name}{a.stat().st_size}'.encode())
    return h.hexdigest()[:12]
def gates(film, new=None):
    g = Path(film) / '.gates.json'; d = json.loads(g.read_text()) if g.exists() else {}
    if new: d.update(new); g.write_text(json.dumps(d, indent=1, ensure_ascii=False))
    return d
STOPLINE = """
STOP HERE. Send {f} to the user and ask one question: {q}
Do not continue before the answer. Then:  mo.py approve {film} {w} "<the user's own words>"
"""
def teaser(film, a):
    import check; e, w, P = check.run(film)
    if e: sys.exit('no teaser: fix the errors above')
    C = P['comps'][str(P['main'])]; t0 = a.t0; S = json.loads((film / 'film.json').read_text()) if (film / 'film.json').exists() else {}
    if t0 is None: t0 = S.get('teaser', 0)
    t1 = min(C['dur'], (a.t1 or t0 + 5)); t0 = max(0, min(t0, t1 - 5)); preview(film, a.k, a.fps, a.out or str(film / 'teaser.mp4'), 4, t0, t1); gates(film, dict(teaser=dict(made=stamp(film), at=_time.time())))
    print(STOPLINE.format(f='teaser.mp4', q='"Is this the right look, rhythm and tone? What should change?"', film=film, w='teaser'))
def film_preview(film, a):
    if not gates(film).get('teaser', {}).get('ok'): sys.exit('GATE 1 is closed: the user has not approved a teaser yet. mo.py teaser, send it, wait for the answer, mo.py approve <film> teaser "their words". For a look of your own use sheet, cuts and frame.')
    import check; e, w, P = check.run(film)
    if e: sys.exit('no preview: fix the errors above')
    preview(film, a.k, a.fps, a.out); gates(film, dict(film=dict(made=stamp(film), at=_time.time())))
    print(STOPLINE.format(f='preview.mp4', q='"Is this film approved, or what should change?"', film=film, w='film'))
def approve(film, rest):
    if len(rest) < 2 or rest[0] not in ('teaser', 'film') or len(rest[1].strip()) < 2: sys.exit('approve <film> teaser|film "the user\'s own words". Your own opinion is not an approval.')
    g = gates(film); w = rest[0]
    if w not in g: sys.exit(f'nothing to approve: there is no {"teaser" if w == "teaser" else "preview"} yet')
    if w == 'film' and g[w]['made'] != stamp(film): sys.exit('the film has changed since that preview. Render the preview again and send it.')
    g[w].update(ok=True, words=' '.join(rest[1:])); gates(film, g); print('approved. Next:', 'finish the whole film, then mo.py preview' if w == 'teaser' else 'mo.py pack')
def status(film):
    g = gates(film); t, v = g.get('teaser', {}), g.get('film', {}); same = v.get('made') == stamp(film)
    for a, b in (('teaser made', bool(t)), ('teaser approved by the user', t.get('ok')), ('whole film previewed, unchanged since', bool(v) and same), ('film approved by the user', v.get('ok') and same)): print('[x]' if b else '[ ]', a)
    print('next:', 'fill film.json, check, look at sheet and cuts, then teaser' if not t else 'wait for the user on the teaser, then approve' if not t.get('ok') else 'finish the film, check, sheet, cuts, then preview' if not v or not same else 'wait for the user on the preview, then approve' if not v.get('ok') else 'pack')
def cuts(film, a):
    P, _ = sim(film); C = P['comps'][str(P['main'])]; L = sorted({round(l['in'], 3) for l in C['layers'] if l.get('src') and 'comp' in l['src'] and l['in'] > .1}) if not (film / 'film.json').exists() else []
    if not L:
        t = 0
        for q in json.loads((film / 'film.json').read_text())['scenes'][:-1]: t += q.get('dur', 3); L.append(t)
        S = json.loads((film / 'film.jsx').read_text().split('var SPEC = ')[1].split(';\n')[0]) if 'var SPEC = ' in (film / 'film.jsx').read_text() else None
        if S: L = list(np.cumsum([q['dur'] for q in S['scenes']])[:-1])
    a.T = [round((x + o) * C['fps']) / C['fps'] for x in L for o in (-.17, -.083, -.042, 0, .042, .125, .25, .5)]; a.cols = 8; a.n = len(a.T); a.out = a.out or str(film / 'cuts.png'); sheet(film, a)
def shots():
    import story
    print('SHOTS  (needed keys | optional keys | seconds | use it for)')
    for k, (n, o, (lo, hi), w) in story.SHOTS.items(): print(f'  {k:<10} {n}  |  {o}  |  {lo}-{hi}  |  {w}')
    print('  every shot also takes:', ' '.join(story.COMMON)); print('CHANGES (key "enter")', ' '.join(sorted(story.CHANGES))); print('WORLDS'); [print(f'  {f.stem:<8}', json.loads(f.read_text())['about']) for f in sorted((ROOT / 'library' / 'worlds').glob('*.json'))]
    print('LIBRARY', ' '.join(str(p.relative_to(ROOT / 'library')) for p in sorted((ROOT / 'library').rglob('*')) if p.suffix in ('.png', '.jpg') and '_seq' not in str(p) and 'screens' not in str(p))); print('TEMPLATES', ' '.join(sorted(p.name for p in (ROOT / 'templates').iterdir() if (p / 'film.jsx').exists() or (p / 'film.json').exists()))); print('Details and examples: references/shots.md')
def doctor():
    ok = True
    def t(n, f):
        nonlocal ok
        try: v = f(); print(f'  ok    {n} {v or ""}')
        except Exception as e: ok = False; print(f'  MISSING {n}: {str(e)[:200]}')
    t('python', lambda: sys.version.split()[0])
    def sk():
        import skia; skia.Surface(8, 8); return skia.__version__
    try: sk()
    except Exception as e:
        if sys.platform.startswith('linux') and shutil.which('apt-get'): print('  installing libegl1 libgl1 for the renderer'); su = [] if os.geteuid() == 0 else ['sudo', '-n']; subprocess.run(su + ['apt-get', 'update', '-qq'], capture_output=True); subprocess.run(su + ['apt-get', 'install', '-y', '-qq', 'libegl1', 'libgl1', 'libfontconfig1'], capture_output=True)
        subprocess.run([sys.executable, '-c', 'import skia']).returncode and print('  the renderer (skia) cannot load:', e)
    t('renderer (skia)', sk); t('text shaping', lambda: __import__('uharfbuzz').__version__); t('node', lambda: subprocess.run([node(), '-v'], capture_output=True, text=True, check=True).stdout.strip()); t('video encoder', lambda: (__import__('render').ffmpeg(), 'ffmpeg')[1]); t('image tools', lambda: __import__('cv2').__version__); t('recorded sounds', lambda: f'{len(list((H / "sounds").glob("*.wav")))} files'); print('  blender', 'found: tools/props.py can render new 3D objects' if shutil.which('blender') else 'not found: fine, use library/props or your image tool')
    if not ok: sys.exit('DOCTOR: something is missing, see above')
    q = Path(__import__('tempfile').mkdtemp()) / 'probe'; q.mkdir(); (q / 'film.json').write_text(json.dumps(dict(name='probe', w=640, h=360, world='terra', scenes=[dict(shot='statement', text='It works', dur=1.4), dict(shot='end', name='Yes', dur=2.4)]))); sim(q); png(renderer(q, json.loads((q / '.work' / 'project.json').read_text()), .5).frame(1)); print('DOCTOR OK: a small film was built and drawn')
def new(f, a):
    if (f / 'film.json').exists() or (f / 'film.jsx').exists(): sys.exit(f'{f} already has a film')
    if a.src: shutil.copytree(ROOT / 'templates' / a.src, f, dirs_exist_ok=True, ignore=shutil.ignore_patterns('.work', '.gates.json', '*.mp4', '*.png' if not (ROOT / 'templates' / a.src / 'assets').exists() else 'sheet.png')); print('copied', a.src, 'to', f, '- every word and picture in it must be replaced by the user\'s'); return
    import story
    w = a.world or 'wave'; (f / 'assets').mkdir(parents=True, exist_ok=True)
    if not (ROOT / 'library' / 'worlds' / (w + '.json')).exists(): sys.exit(f'no world "{w}".' + story.near(w, [x.stem for x in (ROOT / 'library' / 'worlds').glob('*.json')]) + ' For a style of your own: references/fresh.md')
    W, Hh = (int(v) for v in (a.size or '1920x1080').lower().split('x')); (f / 'film.json').write_text(json.dumps(dict(name=f.name, w=W, h=Hh, fps=24, bpm=120, world=dict(base=w), music=dict(style='air', db=-13), notes='line of thought: what does the viewer believe before, and after?', scenes=[]), indent=1)); shutil.copy(ROOT / 'references' / 'brief.md', f / 'brief.md') if (ROOT / 'references' / 'brief.md').exists() else None; print(f'{f}/film.json is ready: write the scenes. mo.py shots lists what exists')
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('cmd'); p.add_argument('film', nargs='?'); p.add_argument('rest', nargs='*'); p.add_argument('--from', dest='src'); p.add_argument('--world'); p.add_argument('--size'); p.add_argument('--n', type=int, default=24); p.add_argument('--cols', type=int); p.add_argument('--t0', type=float); p.add_argument('--t1', type=float); p.add_argument('--out'); p.add_argument('--k', type=float, default=.6667); p.add_argument('--fps', type=float); p.add_argument('--fast', action='store_true'); p.add_argument('--t', type=float); a = p.parse_args(); f = Path(a.film) if a.film else None
    if a.cmd == 'doctor': doctor()
    elif a.cmd == 'shots': shots()
    elif a.film is None: sys.exit(__doc__)
    elif a.cmd == 'new': new(f, a)
    elif not f.is_dir(): sys.exit(f'no film folder {f}')
    elif a.cmd == 'status': status(f)
    elif a.cmd == 'approve': approve(f, a.rest)
    elif a.cmd == 'teaser': teaser(f, a)
    elif a.cmd == 'cuts': cuts(f, a)
    elif a.cmd == 'font': [print(f'{s}  ->  {psname(getfont(f, s))}') for s in a.rest]
    elif a.cmd == 'check': import check; sys.exit(1 if check.run(f, fast=a.fast)[0] else 0)
    elif a.cmd == 'sheet': sheet(f, a)
    elif a.cmd == 'frame': P, _ = sim(f); o = a.out or str(f / 'frame.png'); png(renderer(f, P, a.k).frame(float(a.rest[0]))).save(o); print(o)
    elif a.cmd == 'layout':
        import layout
        if a.t is not None: print(layout.overlay(f, a.t, a.out)); sys.exit(0)
        P, _ = sim(f); F = layout.audit(f, P, sys.modules[__name__])
        for lv, m in F: print('ERROR' if lv == 'E' else 'WARN ', m)
        print('LAYOUT OK' if not F else f'LAYOUT: {len(F)} to look at'); sys.exit(1 if any(l == 'E' for l, _ in F) else 0)
    elif a.cmd == 'preview': film_preview(f, a)
    elif a.cmd == 'pack': pack(f, a.out)
    else: sys.exit(__doc__)
if __name__ == '__main__': main()
