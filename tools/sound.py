#!/usr/bin/env python3
"""Effects: real recordings (CC0, see sounds/SOURCES.md). Music: played by code on recorded instruments (sounds/instruments.ogg).
  sound.py fx <film/assets/sound> [names...]        write the effect set (or only the named ones)
  sound.py music <out.wav> --style bright|drive|doc|essay|air|house --bpm 117 --dur 20 [--key A --minor] [--drop 4.1] [--end 18.5]
  sound.py list"""
import argparse, sys, wave
from pathlib import Path
import numpy as np
SR = 48000
rng = np.random.RandomState(4)
def T(d): return np.arange(int(d * SR)) / SR
def env(n, a, r, p=2.0):
    a = max(1, int(a * SR)); e = np.ones(n); e[:a] = np.linspace(0, 1, a) ** .7; k = n - a; e[a:] = np.exp(-np.arange(k) / (r * SR)) ; f = min(n, 400); e[-f:] *= np.linspace(1, 0, f); return e
def spec(n, lo, hi, tilt=0.0):
    f = np.fft.rfftfreq(n, 1 / SR); s = np.fft.rfft(rng.randn(n)); g = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4) * np.maximum(f, 20) ** tilt; x = np.fft.irfft(s * g, n); return x / (np.abs(x).max() + 1e-9)
def filt(x, lo=None, hi=None):
    n = len(x); f = np.fft.rfftfreq(n, 1 / SR); s = np.fft.rfft(x, axis=0); g = np.ones(len(f))
    if lo: g /= (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi: g /= (1 + (f / hi) ** 4)
    return np.fft.irfft(s * (g if x.ndim == 1 else g[:, None]), n, axis=0)
def sweep(d, f0, f1, bw=.5, seed=0):
    """noise whose band moves from f0 to f1: made of overlapping filtered grains"""
    n = int(d * SR); out = np.zeros(n + 8192); w = np.hanning(4096)
    for i in range(0, n, 1024):
        u = i / n; f = f0 * (f1 / f0) ** u; out[i:i + 4096] += spec(4096, f * (1 - bw * .6), f * (1 + bw), -.2) * w * .4
    return out[:n]
def verb(x, d=1.2, mix=.25, hi=7000):
    n = int(d * SR); st = np.stack([spec(n, 250, hi), spec(n, 250, hi)], 1) * np.exp(-T(d) * 6.9 / d)[:, None]
    X = x if x.ndim == 2 else np.stack([x, x], 1); L = len(X) + n; w = np.fft.irfft(np.fft.rfft(X, L, axis=0) * np.fft.rfft(st, L, axis=0), L, axis=0); w /= np.sqrt((st ** 2).sum(0)) + 1e-9
    o = np.zeros((L, 2)); o[:len(X)] = X; return o + w * mix
def st(x, w=0.0, pan=None):
    """mono to stereo; pan = (from, to) -1..1"""
    if pan: p = np.linspace(pan[0], pan[1], len(x)); return np.stack([x * np.cos((p + 1) * np.pi / 4), x * np.sin((p + 1) * np.pi / 4)], 1) * 1.2
    return np.stack([x, np.roll(x, int(w * SR))], 1)
def norm(x, pk=.8): return x / (np.abs(x).max() + 1e-9) * pk

DIR = Path(__file__).resolve().parent / 'sounds'
def recording(n):
    with wave.open(str(DIR / f'{n}.wav')) as w: return np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()) / 32768.
_B = {}
def bank():
    """notes of real instruments and drums, one file"""
    if not _B:
        import json, subprocess; from render import ffmpeg
        r = subprocess.run([ffmpeg(), '-v', 'error', '-i', str(DIR / 'instruments.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout; x = np.frombuffer(r, '<f4').reshape(-1, 2).astype(float)
        for k, (a, n) in json.loads((DIR / 'instruments.json').read_text()).items(): _B[k] = x[a:a + n]
        for k in list(_B):
            if ':' in k: nm, m = k.split(':'); _B.setdefault('=' + nm, []).append(int(m))
    return _B
def play(inst, m, d, rel=.18, soft=0):
    """one note. m = midi number, d = seconds held. The nearest recorded note, shifted by resampling"""
    B = bank(); q = min(B['=' + inst], key=lambda k: abs(k - m)); x = B[f'{inst}:{q}']; r = 2 ** ((m - q) / 12); t = np.arange(0, len(x) - 1, r); a = np.arange(len(x)); y = np.stack([np.interp(t, a, x[:, c]) for c in (0, 1)], 1); n = min(len(y), int((d + rel) * SR)); y = y[:n].copy(); k = min(n, int(rel * SR)); y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.6
    return filt(y, None, soft) if soft else y
def drum(kit, name, g=1.0): return bank()[f'{kit}.{name}'] * g
def chime():
    o = np.zeros((int(2.4 * SR), 2))
    for i, m in enumerate((67, 74)): x = play('marimba', m, .8, .3, 3500) * .8; v = play('vibes', m, 1.3, .4, 3000) * .3; k = int(i * .11 * SR); o[k:k + len(x)] += x; o[k:k + len(v)] += v
    return norm(verb(o, .9, .1, 4000)[:int(2.2 * SR)], .5)
NAMES = sorted(p.stem for p in DIR.glob('*.wav'))
FX = {n: (lambda n=n: recording(n)) for n in NAMES}; FX['chime'] = chime

def save(p, x):
    x = np.clip(x, -1, 1); x = x[:, None] if x.ndim == 1 else x; Path(p).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), 'wb') as w: w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())

NOTE = {n: i for i, n in enumerate('C C# D D# E F F# G G# A A# B'.split())}
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def midi(f): return 69 + 12 * np.log2(f / 440)
def pluck(f, d, bright=1.0): m = midi(f); g = play('guitar', m, d, .12, 5200); return g * .7 + _fit(play('marimba', m, d, .12, 4200) * .55, g)
def _fit(x, like): o = np.zeros_like(like); n = min(len(x), len(like)); o[:n] = x[:n]; return o
def keys(f, d): return play('rhodes', midi(f), d, .5, 4500)
def piano(f, d): return play('piano', midi(f), d, .5, 5500)
def bell(f, d): return play('vibes', midi(f), d, .5, 4200)
def pad(fs, d, hi=1600):
    n = int(d * SR); x = np.zeros((n, 2))
    for f in fs:
        for nm, g in (('strings', .6), ('warm', .7)):
            y = play(nm, midi(f), 4.2, .5); k = int(1.0 * SR)                       # long chords: overlap the sample with itself
            p = 0
            while p < n: z = y * g; m = min(len(z), n - p); w = np.ones(len(z)); w[:k] = np.linspace(0, 1, k); w[-k:] = np.linspace(1, 0, k); x[p:p + m] += (z * w[:, None])[:m]; p += len(z) - k
    x = filt(x, 140, hi * 1.4); a = min(int(.4 * SR), n // 3); e = np.ones(n); e[:a] = np.linspace(0, 1, a) ** 1.5; e[-a:] = np.linspace(1, 0, a) ** 1.5; return norm(x, 1) * e[:, None]
def bass(f, d, drive=1.0): x = play('fbass' if drive <= 1 else 'sbass', midi(f) + (12 if midi(f) < 28 else 0), d, .08, 2600); t = np.arange(len(x)) / SR; f = f * 2 if midi(f) < 28 else f; return x * .8 + (np.sin(2 * np.pi * f * t) * np.exp(-t / max(.1, d)) * .35)[:, None]
def b808(f, d): t = T(d); x = np.tanh(1.8 * np.sin(2 * np.pi * np.cumsum(f * (1 + .8 * np.exp(-t * 40))) / SR)) * env(len(t), .002, d * .7); return np.stack([x, x], 1) * .8 + _fit(play('sbass', midi(f) + 12, d, .1, 1800) * .35, np.zeros((len(t), 2)))
def kick(soft=False): return drum('acoustic' if soft else 'room', 'kick')
def clap(): return drum('deep', 'clap')
def hat(d=.05): x = drum('acoustic', 'hat' if d < .06 else 'open', .8); n = min(len(x), int(max(.06, d * 2.4) * SR)); return x[:n] * (np.linspace(1, 0, n) ** 1.3)[:, None]
def snap(): return drum('acoustic', 'rim', .8)

def music(style='bright', bpm=117, dur=20, key='A', minor=False, drop=None, end=None):
    """drop = time the drums come in; end = time of the last chord (the rest rings out)"""
    b = 60 / bpm; bar = 4 * b; N = int(dur * SR); out = np.zeros((N + SR * 4, 2)); dr = np.zeros_like(out); end = end or dur - 2.2 * b; drop = bar if drop is None else drop
    r = 57 + (NOTE[key] - 9) % 12 - (12 if NOTE[key] > 4 + 9 else 0); mi = minor
    prog = {'bright': [(0, 0), (-4 if not mi else -4, 0), (5, 0), (7, 0)], 'drive': [(0, 1), (-4, 0), (-2, 0), (-5, 1)], 'doc': [(0, 1), (-4, 0), (3, 0), (-2, 0)], 'essay': [(0, 1), (3, 0), (-4, 0), (-2, 0)], 'air': [(0, 0), (4, 1), (-3, 1), (5, 0)], 'house': [(0, 1), (0, 1), (-4, 0), (-2, 0)]}[style]
    if style == 'bright': prog = [(0, 0), (-3, 1), (5, 0), (7, 0)]
    def ch(root, m, v=(0, 1, 2)): tri = [0, 3 if m else 4, 7, 14, 12]; return [root + tri[i] for i in v]
    def put(buf, x, t, g=1.0, pan=0.0):
        t += hum.uniform(-.004, .006); g *= hum.uniform(.86, 1.08); i = int(max(0, t) * SR)
        if i < 0 or i >= len(buf): return
        x = np.stack([x, x], 1) if x.ndim == 1 else x; x = x * [1 - max(0, pan), 1 + min(0, pan)]; n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n] * g
    nb = int(np.ceil(end / bar)); K, Ks, C, S = kick(), kick(True), clap(), snap(); hum = np.random.RandomState(7)
    for i in range(nb):
        t0 = i * bar; (o, m) = prog[i % 4]; root = r + o; full = t0 >= drop - .01; left = min(bar, end - t0)
        if left < .3 * b: break
        chord = ch(root, m, (0, 1, 2, 3))
        if style in ('bright', 'air', 'essay', 'doc'): put(out, pad([hz(n - (0 if n > root + 10 else 0)) for n in chord], left + .5, {'bright': 1900, 'air': 2600, 'essay': 1100, 'doc': 1300}[style]), t0, .16 if full else .13)
        for s in range(16):
            t = t0 + s * b / 4 
            if t >= end - .02: break
            if style == 'bright':
                if s % 2 == 0: put(out, pluck(hz(chord[(s // 2 * 3) % 4] + 12), .7), t, .15, .5 if s % 4 else -.5); put(out, pluck(hz(chord[(s // 2 * 3) % 4] + 12), .7), t + b * .75, .05, -.5)
                if full:
                    if s % 4 == 0: put(dr, K, t, .55)
                    if s in (4, 12): put(dr, S, t, .28)
                    if s % 4 == 2: put(dr, hat(.05), t, .1, .2)
                    if s % 2: put(dr, hat(.02), t, .04, -.3)
                    if s in (0, 3, 6, 10, 12): put(out, bass(hz(root - 24), b * .45), t, .3)
            elif style == 'drive':
                if s % 4 == 0 or s in (6, 14): put(out, bell(hz(chord[(s // 2) % 3] + 12), 1.1), t, .13, .35 if s % 8 else -.35)
                if full:
                    if s in (0, 6, 10): put(dr, K, t, .6)
                    if s == 8: put(dr, C, t, .42)
                    if s in (0, 6, 10): put(out, b808(hz(root - 24), b * 1.2), t, .36)
                    put(dr, hat(.022), t, .1 if s % 2 == 0 else .05, .25)
                    if s in (7, 15): put(dr, hat(.02), t + b / 8, .07, -.2); put(dr, hat(.02), t + b / 12, .05, .1)
            elif style == 'doc':
                if s % 2 == 0: put(out, piano(hz([root, chord[2], root + 12, chord[1] + 12, chord[2], root + 12, chord[3], chord[2]][s // 2]), 1.6), t, .2 if s % 8 == 0 else .13, .2 if s % 4 else -.2)
                if s % 4 == 0: put(dr, drum('acoustic', 'rim', .5), t, .12, .3)
                if full:
                    if s in (0, 8): put(dr, Ks, t, .5)
                    if s == 0: put(out, bass(hz(root - 24), bar * .8), t, .2)
                    if s in (4, 12): put(dr, hat(.09), t, .05)
            elif style == 'essay':
                if s in (0, 6, 10, 13): put(out, keys(hz(chord[[0, 2, 1, 3][[0, 6, 10, 13].index(s)]] + 12), 2.4), t, .19, [-.3, .3, 0, .4][[0, 6, 10, 13].index(s)])
                if full:
                    if s in (0, 7, 8): put(dr, Ks, t, .5 if s != 7 else .25)
                    if s in (4, 12): put(dr, snap(), t, .13)
                    if s % 2 == 0: put(dr, hat(.02), t, .035, .3)
                    if s == 0: put(out, bass(hz(root - 24), bar * .9), t, .22)
            elif style == 'air':
                if s in (0, 3, 6, 11): put(out, bell(hz(chord[[0, 2, 3, 1][[0, 3, 6, 11].index(s)]] + 24), 1.0), t, .07, [-.4, .4, .1, -.1][[0, 3, 6, 11].index(s)])
                if full:
                    if s in (0, 10): put(dr, Ks, t, .45)
                    if s in (4, 12): put(dr, S, t, .22)
                    if s % 2: put(dr, hat(.015), t, .05, .3)
                    if s == 0: put(out, bass(hz(root - 24), bar * .6), t, .2)
            elif style == 'house':
                if s in (0, 3, 6, 11, 14): [put(out, pluck(hz(n + 12), .3, .4), t, .1, p) for n, p in zip(chord[1:4], (-.4, 0, .4))]
                if full:
                    if s % 4 == 0: put(dr, K, t, .6)
                    if s in (4, 12): put(dr, C, t, .3)
                    if s % 4 == 2: put(dr, hat(.06), t, .13)
                    if s in (2, 3, 6, 7, 10, 14): put(out, bass(hz(root - 24 + (12 if s in (7, 14) else 0)), b * .22, 1.6), t, .32)
    o, m = prog[0]; e = [hz(n) for n in ch(r, m, (0, 1, 2, 4))]
    tail = dur - end + .5
    if style in ('doc', 'essay'): [put(out, keys(f, max(1.5, tail)), end, .22) for f in e]
    else: [put(out, pluck(f * 2, max(1.2, tail)), end, .16) for f in e]
    put(out, pad(e, max(1.2, tail)), end, .13); put(out, bass(e[0] / 4, 1.6), end, .35); put(dr, K if style not in ('doc', 'essay') else Ks, end, .6)
    # the pad and plucks duck under the kick
    duck = np.ones(len(out)); 
    lev = np.abs(filt(dr[:, 0], None, 160)); w = int(.12 * SR); lev = np.convolve(lev, np.exp(-np.arange(w) / (.05 * SR)) / (.05 * SR), 'full')[:len(duck)]; duck = 1 - .45 * np.clip(lev / (lev.max() + 1e-9), 0, 1)
    x = verb(out * duck[:, None], 1.8, .2 if style != 'drive' else .14)[:len(out)] + verb(dr, .5, .06)[:len(dr)]; x = filt(x, 30)[:N]; x = x * .8 + filt(x, 1500) * 1.1 + filt(x, 130) * .2; x = np.tanh(x / (np.percentile(np.abs(x), 99.7) + 1e-9) * .85) * .72; f = int(min(.8, dur / 4) * SR); x[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5; return x

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'list': print('effects:', ' '.join(FX)); print('music styles: bright drive doc essay air house'); sys.exit()
    if a[0] == 'fx':
        d = Path(a[1]); 
        for n in (a[2:] or FX): save(d / f'{n}.wav', FX[n]())
        print('wrote', ' '.join(a[2:] or FX), 'to', d)
    if a[0] == 'music':
        p = argparse.ArgumentParser(); p.add_argument('out'); p.add_argument('--style', default='bright'); p.add_argument('--bpm', type=float, default=110); p.add_argument('--dur', type=float, default=20); p.add_argument('--key', default='A'); p.add_argument('--minor', action='store_true'); p.add_argument('--drop', type=float); p.add_argument('--end', type=float); o = p.parse_args(a[1:]); save(o.out, music(o.style, o.bpm, o.dur, o.key, o.minor, o.drop, o.end)); print('beat %.3fs, bar %.3fs' % (60 / o.bpm, 240 / o.bpm))
