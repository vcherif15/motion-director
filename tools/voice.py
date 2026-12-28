#!/usr/bin/env python3
"""Voiceover by code, with the time of every word.
  voice.py say <film> "text or @script.txt" [--voice af_heart] [--lang en|fr|es|it|pt|ar] [--speed 1.0]
  voice.py time <film> <recording.wav|mp3> [--lang en]     use a real recording (or a voice tool's file) instead
Writes assets/sound/voice.wav and voice.json: [{w, t, e}]. In film.jsx: MG.said('word') gives its time, f.voice() places the file.
English, French, Spanish, Italian, Portuguese: Kokoro (offline, open licence). Arabic and others: edge-tts (online, Microsoft voices)."""
import argparse, json, os, re, subprocess, sys, urllib.request
from pathlib import Path
import numpy as np
C = Path.home() / '.cache' / 'mg-voice'; B = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
DEF = dict(en='af_heart', fr='ff_siwis', es='ef_dora', it='if_sara', pt='pf_dora', ar='ar-DZ-IsmaelNeural'); KL = dict(en='en-us', fr='fr-fr', es='es', it='it', pt='pt-br')
def pip(*p): subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *p], check=True)
def norm(s): return re.sub(r"[^\w']", '', s.lower())
def kokoro(text, voice, lang, speed):
    try: import kokoro_onnx
    except ImportError: pip('kokoro-onnx')
    from kokoro_onnx import Kokoro
    C.mkdir(parents=True, exist_ok=True)
    for f in ('kokoro-v1.0.int8.onnx', 'voices-v1.0.bin'):
        if not (C / f).exists(): print('downloading', f); urllib.request.urlretrieve(B + f, C / (f + '.part')); (C / (f + '.part')).rename(C / f)
    k = Kokoro(str(C / 'kokoro-v1.0.int8.onnx'), str(C / 'voices-v1.0.bin')); out = []; W = []; sr = 24000; n = 0
    for s in re.split(r'(?<=[.!?:])\s+', text.strip()):
        x, sr = k.create(s, voice=voice, speed=speed, lang=KL.get(lang, lang)); a, b = speech(x, sr)
        W += [dict(w=q['w'], t=round(q['t'] + n / sr, 3), e=round(q['e'] + n / sr, 3)) for q in phrases(align(x, sr, s, lang, a, b), x, sr, a, b)]; gap = np.zeros(int(sr * (.3 if s[-1] in '.!?' else .15))); out += [x, gap]; n += len(x) + len(gap)
    return np.concatenate(out), sr, W
def speech(x, sr):
    """first and last moment with sound"""
    h = int(sr * .01); e = np.array([np.abs(x[i:i + h]).max() for i in range(0, max(1, len(x) - h), h)]); q = np.where(e > e.max() * .06)[0]; return q[0] * .01, (q[-1] + 1) * .01
def phrases(W, x, sr, a, b):
    """the pauses at the commas are measured in the sound itself; words are kept inside their own phrase"""
    C = [i for i, w in enumerate(W[:-1]) if w['w'][-1] in ',;:\u2014\u060c']; h = int(sr * .01); e = np.array([np.abs(x[i:i + h]).max() for i in range(0, max(1, len(x) - h), h)]); q = e < e.max() * .06; G = []; i = int(a * 100)
    while i < int(b * 100):
        j = i
        while j < int(b * 100) and q[j]: j += 1
        if j - i >= 9: G.append((j - i, i * .01, j * .01))
        i = max(j, i + 1)
    G = sorted(sorted(G, reverse=True)[:len(C)], key=lambda g: g[1])
    for w in W:                                                      # a word cannot last this long: it was marked too early, during the word before
        if not re.search(r'\d', w['w']) and w['e'] - w['t'] > .4 + .08 * len(w['w']): w['t'] = w['e'] - .2 - .07 * len(w['w'])
    if len(G) < len(C): return W
    S = list(zip([0] + [c + 1 for c in C], [c + 1 for c in C] + [len(W)], [a] + [g[2] for g in G], [g[1] for g in G] + [b]))
    for i, j, t0, t1 in S:
        P = W[i:j]; t = [w['t'] for w in P]; bad = any(v < t0 - .12 or v > t1 - .04 for v in t) or any(v - u < .045 for u, v in zip(t, t[1:]))
        n = [len(w['w']) + 1.5 for w in P]; c = np.cumsum([0] + n) / sum(n)
        for k, w in enumerate(P):
            if bad: w['t'] = t0 + (t1 - t0) * c[k]
        P[0]['t'] = t0
        for k, w in enumerate(P): w['e'] = P[k + 1]['t'] if k + 1 < len(P) else t1
    return W
MODEL = {}
def edge(text, voice, speed):
    try: import edge_tts
    except ImportError: pip('edge-tts')
    import asyncio, edge_tts, tempfile
    W = []; mp3 = tempfile.mktemp('.mp3')
    async def go():
        c = edge_tts.Communicate(text, voice, rate=f'{round((speed - 1) * 100):+d}%', boundary='WordBoundary')
        with open(mp3, 'wb') as f:
            async for ch in c.stream():
                if ch['type'] == 'audio': f.write(ch['data'])
                elif ch['type'] == 'WordBoundary': W.append(dict(w=ch['text'], t=ch['offset'] / 1e7, e=(ch['offset'] + ch['duration']) / 1e7))
    asyncio.run(go()); x, sr = load(mp3); return x, sr, W
def load(p, sr=48000):
    sys.path.insert(0, str(Path(__file__).parent)); from render import ffmpeg
    r = subprocess.run([ffmpeg(), '-v', 'error', '-i', str(p), '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True, check=True).stdout; return np.frombuffer(r, '<i2') / 32768, sr
def resample(x, a, b): return x if a == b else np.interp(np.arange(int(len(x) * b / a)) * a / b, np.arange(len(x)), x)
def align(x, sr, text, lang, a0=0, b0=None):
    """word times from speech recognition, matched back to the script so the spelling stays yours"""
    try: from faster_whisper import WhisperModel
    except ImportError: pip('faster-whisper'); from faster_whisper import WhisperModel
    m = MODEL.get(lang) or MODEL.setdefault(lang, WhisperModel('base.en' if lang == 'en' else 'base', device='cpu', compute_type='int8')); seg, _ = m.transcribe(resample(x, sr, 16000).astype(np.float32), word_timestamps=True, language=lang)
    H = [dict(w=w.word.strip(), t=w.start, e=w.end) for s in seg for w in s.words]
    if not text: return H
    import difflib
    W = text.split(); a = [norm(w) for w in W]; b = [norm(h['w']) for h in H]; T = [None] * len(W)
    for i, j, n in difflib.SequenceMatcher(None, a, b, False).get_matching_blocks():
        for k in range(n): T[i + k] = (H[j + k]['t'], H[j + k]['e'])
    n = len(W); end = len(x) / sr; i = 0
    while i < n:                                                     # words that were not recognised share the gap by length
        if T[i]: i += 1; continue
        j = i
        while j < n and not T[j]: j += 1
        t0 = T[i - 1][1] if i else a0; t1 = T[j][0] if j < n else max(t0 + .1, b0 or end - .2); L = [len(w) + 1 for w in W[i:j]]; c = 0
        for q in range(i, j): T[q] = (t0 + (t1 - t0) * c / sum(L), t0 + (t1 - t0) * (c + L[q - i]) / sum(L)); c += L[q - i]
        i = j
    # recognised times can stick to the silence before a word: keep them in order and inside the spoken part
    R = []; p = a0
    for w, t in zip(W, T): t0 = max(p, t[0], a0); R.append(dict(w=w, t=round(t0, 3), e=round(max(t0 + .05, t[1]), 3))); p = t0 + .04
    return R
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('cmd', choices=['say', 'time']); p.add_argument('film'); p.add_argument('src'); p.add_argument('--voice'); p.add_argument('--lang', default='en'); p.add_argument('--speed', type=float, default=1.0); p.add_argument('--text', default=''); a = p.parse_args()
    d = Path(a.film) / 'assets' / 'sound'; d.mkdir(parents=True, exist_ok=True); W = None
    if a.cmd == 'say':
        text = Path(a.src[1:]).read_text() if a.src.startswith('@') else a.src; text = ' '.join(text.split()); v = a.voice or DEF.get(a.lang) or sys.exit('give --voice for this language')
        x, sr, W = edge(text, v, a.speed) if '-' in v else kokoro(text, v, a.lang, a.speed)
    else: x, sr = load(a.src); text = ' '.join(a.text.split())
    if not W: W = align(np.asarray(x), sr, text, a.lang)
    y = resample(np.asarray(x, float), sr, 48000); y = y / (np.abs(y).max() + 1e-9) * .85
    from sound import save
    save(d / 'voice.wav', y); (Path(a.film) / 'voice.json').write_text(json.dumps(W, ensure_ascii=False, indent=0)); print(f'{len(y) / 48000:.2f} s'); print('  '.join(f"{w['w']}@{w['t']:.2f}" for w in W))
if __name__ == '__main__': sys.path.insert(0, str(Path(__file__).parent)); main()
