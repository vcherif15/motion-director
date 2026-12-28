"""Surfaces and light that no font or shape gives: printed dots, light leak, burst, paper, torn edge, sky. All white or grey, the film colours them.
  textures.py <out dir> [names|all]     names: halftone leak burst paper torn sky"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
R = np.random.RandomState(9)
def fbm(h, w, base=4, oct=6, gain=.52, sx=1.0):
    out = np.zeros((h, w)); a = 1.; t = 0
    for i in range(oct):
        n = base * 2 ** i; g = R.rand(max(2, int(n * h / w)) + 1, max(2, int(n / sx)) + 1); out += a * np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255; t += a; a *= gain
    return out / t
def alpha(a, name): a = np.clip(a, 0, 255).astype(np.uint8); Image.fromarray(np.dstack([np.full_like(a, 255)] * 3 + [a])).save(name)
def halftone(d):
    S = 900; K = 2; st = 15 * K; im = Image.new('L', (S * K, S * K), 0); q = ImageDraw.Draw(im)
    for j in range(-2, S * K // st + 2):
        for i in range(-2, S * K // st + 2):
            x, y = i * st + (j % 2) * st / 2, S * K - j * st * .87; u = np.hypot(x / (S * K), (S * K - y) / (S * K)); r = st * .56 * max(0, 1 - u / .95) ** 1.15
            if r > .8: q.ellipse([x - r, y - r, x + r, y + r], fill=255)
    alpha(np.asarray(im.resize((S, S), Image.LANCZOS)), d / 'halftone.png')
def leak(d):
    h, w = 540, 960; y, x = np.mgrid[0:h, 0:w]; x = x / w; y = y / h; c = np.zeros((h, w, 3))
    for cx, cy, r, col, p in ((.18, -.05, .42, (255, 214, 190), 1.), (.30, -.1, .75, (255, 120, 190), .5), (1.02, .9, .4, (150, 110, 255), .55)): g = np.exp(-(((x - cx) / r) ** 2 + ((y - cy) / r) ** 2) * 2.2) * p; c += g[..., None] * np.array(col)
    a = np.arctan2(y + .1, x - .18); ray = (np.sin(a * 23) * .5 + np.sin(a * 41 + 1) * .3 + .5).clip(0, 1); c += (ray * np.exp(-np.hypot(x - .18, y + .1) * 2.6) * 60)[..., None]; c *= np.clip(np.minimum.reduce([x, 1 - x]) * 20 + .6, 0, 1)[..., None]
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(d / 'leak.jpg', quality=92)
def burst(d):
    h, w = 1080, 1920; y, x = np.mgrid[0:h, 0:w]; a = np.arctan2(y - h / 2, x - w / 2); r = np.hypot(x - w / 2, y - h / 2) / (w / 2); n = 260; v = R.rand(n) ** 3; s = R.rand(n) * .5 + .08; e = R.rand(n) * .7 + .35; k = ((a + np.pi) / (2 * np.pi) * n) % n; i = k.astype(int); f = np.abs(k - i - .5) * 2; m = (1 - f) ** .7 * v[i] * np.clip((r - s[i]) * 5, 0, 1) * np.clip((e[i] + .3 - r) * 4, 0, 1); alpha(m * 330, d / 'burst.png')
def paper(d):
    h, w = 1080, 1920; n = fbm(h, w, 3, 3) * 14 + R.randn(h, w) * 3.2 + np.asarray(Image.fromarray((R.rand(h, w) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), float) * .16; g = 247 + (n - n.mean()) * 1.0; im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)); q = ImageDraw.Draw(im)
    for _ in range(420): x, y, a = R.rand() * w, R.rand() * h, R.rand() * 6.3; l = R.rand() * 22 + 5; q.line([x, y, x + np.cos(a) * l, y + np.sin(a) * l], fill=int(212 + R.rand() * 24), width=1)
    im.filter(ImageFilter.GaussianBlur(.5)).convert('RGB').save(d / 'paper.jpg', quality=90)
def torn(d):
    h, w = 1500, 620
    def edge(seed): r = np.random.RandomState(seed); z = np.zeros(h); [z.__iadd__(np.interp(np.arange(h), np.linspace(0, h, n), r.randn(n)) * a) for n, a in ((9, 20), (34, 9), (120, 4), (420, 1.8))]; return z
    a = np.zeros((h, w)); x = np.arange(w)[None]; L, Q = 70 + edge(1), w - 70 + edge(2); a = np.clip(x - L[:, None], 0, 1) * np.clip(Q[:, None] - x, 0, 1) * 255; alpha(a, d / 'torn.png')
def sky(d):
    h, w = 1400, 2400; y = np.linspace(0, 1, h)[:, None]; top, low = np.array([104, 190, 222.]), np.array([198, 232, 236.]); c = (top * (1 - y ** 1.2)[..., None] + low * (y ** 1.2)[..., None]) * np.ones((h, w, 1)); q = fbm(h, w, 3, 7, .54, 1.25); q = (q - q.min()) / (q.max() - q.min()); wob = fbm(h, w, 2, 3); m = np.clip((q * .72 + wob * .42 - .60) * 5.2, 0, 1); m = m * m * (3 - 2 * m)
    lit = np.clip((q - np.roll(q, (26, 20), (0, 1))) * 5 + .74, .5, 1.05)[..., None]; cl = np.array([255, 251, 246.]) * lit + np.array([196, 206, 232.]) * (1 - np.clip(lit, 0, 1)); c = c * (1 - m[..., None]) + cl * m[..., None]; yy, xx = np.mgrid[0:h, 0:w]; s = np.exp(-np.hypot((xx - w * .24) / w, (yy - h * .02) / w) * 7.5); an = np.arctan2(yy - h * .02, xx - w * .24); s = s * (1 + .22 * np.sin(an * 17) + .15 * np.sin(an * 31 + 2)); c = c + (255 - c) * np.clip(s * 1.05, 0, 1)[..., None]
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3.2)).save(d / 'sky.jpg', quality=92)
if __name__ == '__main__':
    d = Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True); N = sys.argv[2:] or ['all']; A = dict(halftone=halftone, leak=leak, burst=burst, paper=paper, torn=torn, sky=sky)
    for n in (A if N == ['all'] else N): A[n](d); print('texture', n)
