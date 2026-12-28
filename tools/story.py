"""film.json -> film.jsx. Checks the storyboard, fetches fonts, library pictures, sounds and music, then writes the script the engine runs.
Every message says what is wrong, where, and what to write instead."""
import json, re, shutil, sys, wave, hashlib, difflib
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parent; LIB = ROOT / 'library'
PIC = re.compile(r'\.(png|jpe?g|mp4|mov)$', re.I)
# shot: (needed keys, optional keys, seconds [least, most], what it is for)
SHOTS = {
 'swarm': ('cards', 'plate bg from hero beat', (2, 4), 'noise, demand, too many messages; opens a film'),
 'press': ('label', 'plate bg pill word at close', (1.5, 3), 'the decision: one button, very close, clicked'),
 'behind': ('word object', 'left right bg ink sub', (1.8, 3.5), 'one word behind one object: the calm answer'),
 'split': ('title', 'list thumbs object bg', (2.4, 5), 'what you get: a panel rises, title, pictures, list'),
 'unpack': ('word back front tabs', 'at bg', (2, 3.5), 'everything included: a folder opens'),
 'app': ('brand nav title tiles', 'pills pick bg', (2.4, 5), 'the product itself: an interface with a pointer'),
 'leader': ('words', 'bg', (1.5, 5), 'two to five single words; one with ! in front runs through at giant size'),
 'end': ('name', 'line action mark big mono stroke bg hit ink', (2.4, 5), 'the last picture'),
 'prompt': ('ask', 'hello steps bg', (2.5, 7), 'somebody asks, the machine works'),
 'statement': ('text', 'note object align bg beat ink size t by', (1.4, 4), 'one sentence, big'),
 'stat': ('value label', 'unit bars names hot from bg', (2, 4), 'one number and what it means'),
 'collage': ('cutout text', 'tag side tone back ring ringColor bg mono size', (2, 5), 'paper cut-out with words on strips'),
 'timeline': ('stops', 'bg line', (3, 9), 'two to five moments in time, the camera walks'),
 'cards': ('cards', 'title bg', (2.4, 5), 'two to four things of equal weight'),
 'code': ('file lines', 'title hot light bg', (2.4, 5), 'code that writes itself'),
 'picture': ('image', 'text focus mono', (1.4, 4), 'a photograph full frame, words on it'),
 'compare': ('left right', 'leftImage rightImage', (2.2, 4.5), 'before and after')}
COMMON = 'shot dur enter dir at color letterbox micro microColor'.split()
CHANGES = {'cut', 'zoom', 'impact', 'push', 'page', 'iris', 'tear', 'settle'}
WORN = re.compile(r'\b(unlock|unleash|elevate|seamless(ly)?|revolutioni[sz]e|game.?chang\w*|cutting.edge|next.level|supercharge|empower\w*|effortless(ly)?|the future of|transform your|say goodbye|look no further)\b', re.I)
def words(q): return len(re.findall(r'\w+', ' '.join(v for v in flat({k: v for k, v in q.items() if k not in ('nav', 'cards', 'lines', 'tabs', 'shot', 'enter', 'brand', 'bg', 'pills', 'tiles', 'thumbs', 'list', 'mark', 'micro', 'names', 'ask', 'steps', 'action')}) if not PIC.search(v) and not v.startswith('#'))))
def flat(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from flat(v)
    elif isinstance(o, list):
        for v in o: yield from flat(v)
def near(w, L): m = difflib.get_close_matches(str(w), list(L), 1, .4); return f' Did you mean "{m[0]}"?' if m else f' Known: {", ".join(sorted(L))}.'
def world(q):
    if isinstance(q, str): q = dict(base=q)
    base = {}
    if 'base' in q:
        f = LIB / 'worlds' / (q['base'] + '.json')
        if not f.exists(): sys.exit(f'STORY ERROR no world "{q["base"]}".' + near(q['base'], [x.stem for x in f.parent.glob('*.json')]))
        base = json.loads(f.read_text())
    for k, v in q.items(): base[k] = {**base[k], **v} if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return base
def takes(film):
    """three takes of every recording: a hand never makes the same sound twice"""
    out = film / 'assets' / 'sound'; out.mkdir(parents=True, exist_ok=True)
    for f in sorted((H / 'sounds').glob('*.wav')):
        if (out / f'{f.stem}_c.wav').exists() and (out / f.name).exists(): continue
        with wave.open(str(f)) as w: p = w.getparams(); x = np.frombuffer(w.readframes(p.nframes), '<i2').reshape(-1, p.nchannels).astype(float)
        for tag, sp, g, lp in (('', 1, 1, 0), ('_b', 1.045, .9, 1), ('_c', .955, .95, 2)):
            y = x if sp == 1 else np.stack([np.interp(np.arange(0, len(x) - 1, sp), np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], 1)
            for _ in range(lp): y = .75 * y + .25 * np.vstack([y[:1], y[:-1]])
            with wave.open(str(out / f'{f.stem}{tag}.wav'), 'wb') as w: w.setparams(p._replace(nframes=0)); w.writeframes(np.clip(y * g, -32768, 32767).astype('<i2').tobytes())
def build(film, mo):
    film = Path(film); A = film / 'assets'; A.mkdir(parents=True, exist_ok=True); E, W = [], []
    try: S = json.loads((film / 'film.json').read_text('utf-8'))
    except json.JSONDecodeError as e: sys.exit(f'STORY ERROR film.json is not valid JSON, line {e.lineno}: {e.msg}. A comma missing or one too many just before that place.')
    for k in ('name', 'w', 'h', 'world', 'scenes'):
        if k not in S: E.append(f'film.json needs "{k}"')
    if not S.get('scenes'): E.append('film.json has no scenes yet. mo.py shots lists what exists; references/shots.md shows each one filled in')
    if E: stop(E)
    S['w'], S['h'], S['fps'] = int(S['w']), int(S['h']), int(S.get('fps', 24)); wd = world(S['world']); own = re.findall(r'DR\.shots\.(\w+)\s*=', (film / 'shots.jsx').read_text()) if (film / 'shots.jsx').exists() else []
    ownc = re.findall(r'DR\.changes\.(\w+)\s*=', (film / 'shots.jsx').read_text()) if own or (film / 'shots.jsx').exists() else []
    beat = 60 / S['bpm'] / 2 if S.get('bpm') else None; n = len(S['scenes']); seq = []; T = 0
    def pic(v, where):
        """a picture of the film, or one of the library (copied in)"""
        if (A / v).exists(): return v
        if (LIB / v).exists():
            d = A / 'lib' / v; d.parent.mkdir(parents=True, exist_ok=True); src = LIB / v; m = re.match(r'(.*?)(\d{3})(\.\w+)$', src.name)
            if m: [shutil.copy(x, d.parent / x.name) for x in src.parent.glob(m[1] + '[0-9]*' + m[3])]
            else: shutil.copy(src, d)
            return 'lib/' + v
        have = [str(x.relative_to(A)) for x in A.rglob('*') if PIC.search(x.name) and 'lib' not in x.parts] + [str(x.relative_to(LIB)) for x in LIB.rglob('*') if PIC.search(x.name) and '_seq' not in str(x)]
        E.append(f'{where}: no picture "{v}" in assets/ or in the library.' + near(v, have)); return v
    def fix(o, where): return pic(o, where) if isinstance(o, str) and PIC.search(o) else [fix(x, where) for x in o] if isinstance(o, list) else {k: fix(x, where) for k, x in o.items()} if isinstance(o, dict) else o
    for i, q in enumerate(S['scenes']):
        w = f'scene {i + 1} ({q.get("shot")})'; s = q.get('shot')
        if s not in SHOTS and s not in own: E.append(f'{w}: no such shot.' + near(s, list(SHOTS) + own)); continue
        if s in SHOTS:
            need, may, (lo, hi), _ = SHOTS[s]
            for k in need.split():
                if k not in q: E.append(f'{w}: needs "{k}"')
            for k in q:
                if k not in need.split() + may.split() + COMMON: E.append(f'{w}: does not know "{k}".' + near(k, need.split() + may.split() + COMMON))
        else: lo, hi = 1, 9
        d = float(q.get('dur', (lo + hi) / 2)); d = max(1, round(d / beat)) * beat if beat else d; a = round(T * S['fps']); T += d; q['dur'] = (round(T * S['fps']) - a) / S['fps']
        if not lo - .35 <= q['dur'] <= hi + .6: W.append(f'{w}: {q["dur"]:.2f} s; this shot works between {lo} and {hi} s')
        c = words(q); 
        if c * .2 + .35 > q['dur']: W.append(f'{w}: {c} words in {q["dur"]:.1f} s cannot be read. {int((q["dur"] - .35) / .2)} words at most, or give it {c * .2 + .4:.1f} s')
        if 'enter' in q and q['enter'] not in CHANGES | set(ownc): E.append(f'{w}: no change of scene "{q["enter"]}".' + near(q['enter'], CHANGES))
        for v in flat({k: v for k, v in q.items() if k not in ('lines',)}):
            m = WORN.search(v)
            if m: W.append(f'{w}: "{m[0]}" is worn out advertising language. Say the fact: what exactly happens, how much, for whom')
        for k in ('list', 'nav', 'pills', 'tabs', 'thumbs', 'tiles', 'steps', 'stops', 'cards'):
            mx = dict(list=6, nav=6, pills=5, tabs=4, thumbs=4, tiles=6, steps=4, stops=5, cards=12 if s == 'swarm' else 4)[k]
            if isinstance(q.get(k), list) and len(q[k]) > mx: E.append(f'{w}: "{k}" holds {mx} at most, this one has {len(q[k])}')
        S['scenes'][i] = {k: fix(v, w) if k not in ('lines', 'file') else v for k, v in q.items()}; seq.append(s)
    for i in range(1, n):
        if seq[i] == seq[i - 1]: W.append(f'scenes {i} and {i + 1} are both "{seq[i]}": the same picture twice reads as slides. Take another shot for one of them')
    ent = [q.get('enter', wd['enter']) for q in S['scenes'][1:]]
    if ent.count('impact') > 3: E.append(f'{ent.count("impact")} impacts: three at most, a shock that repeats is noise (and unsafe for sensitive viewers)')
    if n > 4 and len(set(ent)) == 1: W.append(f'every change of scene is "{ent[0]}": use at least two kinds, and one that belongs to the story')
    if seq and seq[-1] != 'end' and seq[-1] in SHOTS: W.append('the film has no "end" shot: the last picture should rest with the name for 2 s or more')
    if film.resolve().parent != ROOT / 'templates':
        mine = {v for v in flat(S['scenes']) if len(v) > 7 and ' ' in v.strip()}
        for t in (ROOT / 'templates').glob('*/film.json'):
            left = mine & {v for v in flat(json.loads(t.read_text())['scenes']) if not PIC.search(v)}
            if left and not S.get('demo'): E.append(f'{len(left)} texts are still the ones of the template "{t.parent.name}": {"; ".join(sorted(left)[:4])}. Write the words of this film')
    if E: stop(E)
    fonts = {}; wf = {**wd['fonts'], **S.get('fonts', {})}
    for r, spec in wf.items():
        if r == 'mono' and not any(s == 'code' for s in seq) and not own: continue
        fonts[r] = mo.psname(film / 'fonts' / spec) if spec.endswith(('.ttf', '.otf')) else mo.psname(mo.getfont(film, spec))
    S['fonts'] = fonts; S['world'] = {k: wd[k] for k in ('color', 'type', 'camera', 'finish', 'enter')}; ld = S.get('lead', wd.get('lead')); S['lead'] = None if not ld else dict(ld, file=pic(ld['file'], 'lead')) if isinstance(ld, dict) else dict(file=pic(ld, 'lead'), seq='_seq' in ld)
    if S['world']['finish'].get('paper'): S['world']['finish']['paper'] = pic(S['world']['finish']['paper'], 'world')
    S['fx'] = {k: pic(f'fx/{k}.{e}', 'world') for k, e in (('halftone', 'png'), ('leak', 'jpg'), ('burst', 'png'), ('torn', 'png'))}; takes(film); Sd = A / 'sound'
    m = S.get('music')
    if isinstance(m, dict) and 'style' in m:
        import sound; last = T - S['scenes'][-1]['dur']; key = hashlib.md5(json.dumps([m, T, last, S.get('bpm')]).encode()).hexdigest()[:8]; f = Sd / 'music.wav'; tag = film / '.work' / 'music.key'; tag.parent.mkdir(exist_ok=True)
        if not f.exists() or not tag.exists() or tag.read_text() != key: sound.save(str(f), sound.music(m['style'], S.get('bpm', 110), T + .5, m.get('key', 'A'), m.get('minor', False), m.get('drop'), m.get('end', last))); tag.write_text(key)
        S['music'] = dict(file='music.wav', db=m.get('db', -13), fade=m.get('fade', 1.2))
    elif isinstance(m, dict) and not (Sd / m['file']).exists(): stop([f'music: put {m["file"]} into assets/sound/'])
    if S.get('voice') and not (Sd / 'voice.wav').exists(): stop(['voice: assets/sound/voice.wav is missing. See references/sound.md, "Voice"'])
    ok = S.pop('ok', []); out = [f'/* made from film.json by mo.py: change film.json, not this file */'] + [f'// ok: {x}' for x in ok] + ['var SPEC = ' + json.dumps({k: v for k, v in S.items() if k not in ('teaser', 'notes', 'bpm')}, ensure_ascii=False, indent=1) + ';']
    if (film / 'shots.jsx').exists(): out.append((film / 'shots.jsx').read_text('utf-8'))
    out.append('DR.run(SPEC);\n'); txt = '\n'.join(out)
    if not (film / 'film.jsx').exists() or (film / 'film.jsx').read_text('utf-8') != txt: (film / 'film.jsx').write_text(txt, 'utf-8')
    return W
def stop(E): [print('STORY ERROR', e) for e in E]; sys.exit(1)
