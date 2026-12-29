# Every sound is made here from scratch: instruments, effects, gibberish voices and a new tune for every video.
import numpy as np, subprocess, zlib, functools
from draw import _lib, fp
SR = 48000; PI2 = 2 * np.pi
N = lambda s: int(round(s * SR))
def tt(d): return np.arange(N(d)) / SR
def rngs(k): return np.random.default_rng(zlib.crc32(str(k).encode()))
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def hz(n): # 'C#4' or a midi number
    if isinstance(n, (int, float)): return 440 * 2 ** ((n - 69) / 12)
    m = NOTE[n[0]] + (1 if '#' in n else -1 if 'b' in n[1:] else 0) + 12 * (int(n[-1]) + 1); return 440 * 2 ** ((m - 69) / 12)
@functools.lru_cache(maxsize=None)
def butter(kind, f, n): # Butterworth filters, as pairs of poles
    p = np.exp(1j * np.pi * (2 * np.arange(n) + n + 1) / (2 * n)); w = 2 * SR * np.tan(np.pi * np.array(f) / SR)
    if kind == 'bandpass': b, w0 = (w[1] - w[0]) / 2, np.sqrt(w[0] * w[1]); q = np.sqrt((p * b) ** 2 - w0 ** 2 + 0j); p = np.r_[p * b + q, p * b - q]; at = np.exp(2j * np.arctan(w0 / (2 * SR))); num = (1, 0, -1)
    else: p = p * w if kind == 'lowpass' else w / p; at = 1 if kind == 'lowpass' else -1; num = (1, 2, 1) if kind == 'lowpass' else (1, -2, 1)
    p = (2 * SR + p) / (2 * SR - p); o = []
    for z in p:
        if z.imag < -1e-9: continue
        one = abs(z.imag) <= 1e-9; b = (1, num[1] / 2, 0) if one else num; a = (1, -z.real, 0) if one else (1, -2 * z.real, abs(z) ** 2); g = abs(np.polyval(a, at) / np.polyval(b, at)); o.append((*(np.array(b) * g), *a[1:]))
    return np.array(o)
def run(x, f): x = np.array(x, float); f = np.ascontiguousarray(f, float); _lib.filters(fp(x), len(x), fp(f), len(f)); return x
def filt(x, kind, f, order=2): return run(x, butter(kind, f, order))
def env(n, a=.004, d=.2, s=0., r=.02, dur=None): # attack, decay to a level, release
    t = np.arange(n) / SR; e = np.minimum(t / a, 1) * (s + (1 - s) * np.exp(-np.maximum(t - a, 0) / d)); k = N(r); e[-k:] *= np.linspace(1, 0, min(k, n))[-n:]; return e
def saw(f, t, det=0.): ph = np.cumsum(np.broadcast_to(f, t.shape)) / SR + det; return 2 * (ph % 1) - 1
def sqr(f, t, w=.5): ph = np.cumsum(np.broadcast_to(f, t.shape)) / SR; return np.where(ph % 1 < w, 1., -1.) - (2 * w - 1)
def sin_(f, t): return np.sin(PI2 * np.cumsum(np.broadcast_to(f, t.shape)) / SR)
def noise(d, k=0): return rngs(('n', k, d)).uniform(-1, 1, N(d))
# ---- drums
def kick(v=1.): t = tt(.32); return v * (np.sin(PI2 * (48 * t + 34 * (1 - np.exp(-t * 32)) / 1.0 * .12 * 10 / 3.4)) * np.exp(-t * 11) + .25 * noise(.32, 1) * np.exp(-t * 400))
def snare(v=1.): t = tt(.22); return v * .8 * (filt(noise(.22, 2), 'bandpass', (1200, 9000)) * np.exp(-t * 20) * 1.2 + np.sin(PI2 * 195 * t) * np.exp(-t * 32) * .6)
def clap(v=1.):
    t = tt(.25); e = sum(np.exp(-np.maximum(t - q, 0) * 220) * (t >= q) for q in (0, .011, .022)) + 1.1 * np.exp(-np.maximum(t - .03, 0) * 24) * (t >= .03); return v * .8 * filt(noise(.25, 3), 'bandpass', (900, 5200)) * e
def hat(v=1., o=False): d = .22 if o else .06; t = tt(d); return v * .35 * filt(noise(d, 4), 'highpass', 7500, 4) * np.exp(-t * (14 if o else 75))
def tom(f=110, v=1.): t = tt(.3); return v * np.sin(PI2 * np.cumsum(f * (1 + .7 * np.exp(-t * 30))) / SR) * np.exp(-t * 12)
def crash(v=1.): t = tt(1.6); return v * .4 * filt(noise(1.6, 5), 'highpass', 4500, 2) * np.exp(-t * 3)
# ---- tones
def bass(n, d, v=1.): t = tt(d); f = hz(n); return v * np.tanh(1.6 * (filt(saw(f, t), 'lowpass', min(700, f * 7)) * .8 + np.sin(PI2 * f * t) * .7)) * env(len(t), .004, d * .8, .35, .02)
def sub(n, d, v=1.): t = tt(d); f = hz(n); return v * np.tanh(2.2 * np.sin(PI2 * np.cumsum(f * (1 + .8 * np.exp(-t * 45))) / SR) * np.exp(-t * 2.2 / max(d, .2)) ) * env(len(t), .002, 9, 1, .04)
def tuba(n, d, v=1.): t = tt(d); f = hz(n); return v * filt(saw(f, t) * .6 + sqr(f, t, .35) * .3, 'lowpass', f * 5) * env(len(t), .018, d * .7, .3, .03)
def pizz(n, d=.5, v=1.): # a plucked string
    f = hz(n); p = max(2, int(SR / f)); b = noise(p / SR + 1e-4, ('p', n))[:p]; b = np.convolve(b, np.ones(5) / 5, 'same'); x = np.zeros(N(d)); x[:p] = b; y = x; _lib.string(fp(y), len(y), p, .497); return v * 1.6 * y * env(len(y), .001, d * .45, 0, .03)
def marimba(n, d=.45, v=1.): t = tt(d); f = hz(n); return v * (np.sin(PI2 * f * t) * np.exp(-t * 8) + .35 * np.sin(PI2 * f * 3.93 * t) * np.exp(-t * 26) + .1 * np.sin(PI2 * f * 9.2 * t) * np.exp(-t * 60)) * env(len(t), .002, 9, 1, .03)
def box(n, d=1.2, v=1.): t = tt(d); f = hz(n); return v * .8 * (np.sin(PI2 * f * t) * np.exp(-t * 3.6) + .28 * np.sin(PI2 * f * 2.99 * t) * np.exp(-t * 7) + .15 * np.sin(PI2 * f * 5.4 * t) * np.exp(-t * 13)) * env(len(t), .001, 9, 1, .05)
def pluck(n, d=.3, v=1.): t = tt(d); f = hz(n); x = saw(f, t) * .5 + saw(f * 1.006, t, .3) * .5 + sqr(f, t, .3) * .3; e = np.exp(-t * 9); lo = filt(x, 'lowpass', 900); hi = filt(x, 'lowpass', 5200); return v * (lo * (1 - np.exp(-t * 18)) + hi * np.exp(-t * 18)) * e * env(len(t), .002, 9, 1, .02)
def lead(n, d, v=1., vib=.006): t = tt(d); f = hz(n) * (1 + vib * np.sin(PI2 * 5.5 * t) * np.minimum(t * 4, 1)); return v * filt(sqr(f, t, .25) * .5 + sqr(f * 1.004, t, .5) * .3, 'lowpass', 5200) * env(len(t), .006, d, .6, .03)
def kazoo(n, d, v=1., wob=.02): t = tt(d); f = hz(n) * (1 + wob * np.sin(PI2 * 6 * t) - .05 * np.exp(-t * 22)); x = saw(f, t); return v * .9 * filt(np.tanh(3 * (filt(x, 'bandpass', (350, 2600)))), 'lowpass', 4200) * env(len(t), .02, d, .8, .04)
def cow(n, d=.3, v=1.): t = tt(d); f = hz(n); return v * .8 * filt(np.tanh(1.7 * (sqr(f, t) + sqr(f * 1.483, t) * .8)), 'bandpass', (max(300, f * .9), 7000)) * (np.exp(-t * 14) * .8 + .3 * np.exp(-t * 60))
def brass(n, d, v=1.): t = tt(d); f = hz(n) * (1 - .03 * np.exp(-t * 30)); x = sum(saw(f * k, t, i * .27) for i, k in enumerate((1, 1.005, .995))) / 3; return v * (filt(x, 'lowpass', 900) * .5 + filt(x, 'lowpass', 3600) * np.minimum(t / .05, 1) * .7) * env(len(t), .015, d, .75, .05)
def pad(ns, d, v=1., cut=1400): t = tt(d); x = sum(saw(hz(n) * k, t, i * .13 + j * .4) for j, n in enumerate(ns) for i, k in enumerate((1, 1.004, .997))) / (3 * len(ns)); return v * filt(x, 'lowpass', cut) * env(len(t), min(.3, d * .3), 99, 1, min(.4, d * .4))
def organ(ns, d, v=1.): ns = ns if isinstance(ns, tuple) else (ns,); t = tt(d); return v * sum(sum(np.sin(PI2 * hz(n) * h * t) * a for h, a in ((1, .6), (2, .4), (3, .22), (4, .12))) for n in ns) / len(ns) * env(len(t), .008, 9, 1, .03)
# ---- effects
def whoosh(d=.45, v=1., up=True, k=0):
    t = tt(d); u = t / d; e = np.sin(np.pi * u) ** 1.6; x = noise(d, ('w', k)); o = np.zeros_like(x); c = np.geomspace(500, 5000, 12) if up else np.geomspace(5000, 400, 12); L = len(x)
    for i, f in enumerate(c): w = np.exp(-((u - (i + .5) / 12) * 9) ** 2); o += filt(x, 'bandpass', (f * .7, f * 1.4)) * w
    return v * 1.3 * o * e
def pop(f=520, v=1.): t = tt(.11); return v * np.sin(PI2 * np.cumsum(f * (1 + 1.5 * t / .11)) / SR) * np.exp(-t * 32) * env(len(t), .002, 9, 1, .02)
def boing(f=190, v=1., d=.16): t = tt(d); return v * sin_(f * (1 + 1.1 * (t / d) ** .7), t) * np.exp(-t * 16) * env(len(t), .004, 9, 1, .03) + v * .25 * filt(noise(d, 6), 'lowpass', 900) * np.exp(-t * 50)
def land(v=1.): t = tt(.12); return v * (.7 * filt(noise(.12, 7), 'bandpass', (300, 2600)) * np.exp(-t * 42) + .6 * np.sin(PI2 * 95 * t) * np.exp(-t * 40))
def splash(v=1.):
    t = tt(.8); x = filt(noise(.8, 8), 'bandpass', (500, 6500)) * (np.exp(-t * 7) * np.minimum(t / .015, 1)); r = rngs('sp')
    for i in range(16): a = r.uniform(.05, .6); f = r.uniform(500, 1500); q = tt(.07); b = np.sin(PI2 * np.cumsum(f * (1 + 1.3 * q / .07)) / SR) * np.exp(-q * 45) * .35; i0 = N(a); x[i0:i0 + len(b)] += b[:len(x) - i0]
    return v * .8 * x
def drip(f=900, v=1.): t = tt(.09); return v * np.sin(PI2 * np.cumsum(f * (1 + 1.2 * t / .09)) / SR) * np.exp(-t * 38)
def sizzle(d=1., v=1.): x = filt(noise(d, 9), 'highpass', 3800, 3); r = rngs('sz'); m = np.convolve((r.random(len(x)) < .0012).astype(float), np.exp(-np.arange(900) / 160), 'same'); return v * .5 * (x * .35 + x * np.minimum(m, 1.5)) * env(len(x), .08, 99, 1, .15)
def boom(v=1., f=52, d=1.3): t = tt(d); return v * .62 * np.tanh(2.4 * np.sin(PI2 * np.cumsum(f * (1 + 2.2 * np.exp(-t * 26))) / SR) * np.exp(-t * 3.2)) + v * .45 * np.sin(PI2 * np.cumsum(f * 3.2 * (1 + np.exp(-t * 30))) / SR) * np.exp(-t * 12) + v * .3 * filt(noise(d, 10), 'lowpass', 700) * np.exp(-t * 9)
def ding(n='E6', v=1.): t = tt(.9); f = hz(n); return v * .6 * (np.sin(PI2 * f * t) + .5 * np.sin(PI2 * f * 2.01 * t) * np.exp(-t * 4) + .25 * np.sin(PI2 * f * 3.9 * t) * np.exp(-t * 9)) * np.exp(-t * 5) * env(len(t), .001, 9, 1, .05)
def coin(v=1., k=0): return mixat(.6, (0, ding(76 + k * 2 + 7, .5 * v)), (.07, ding(76 + k * 2 + 12, .7 * v)))
def scratch(v=1.): # the music stops
    d = .5; t = tt(d); f = np.interp(t, (0, .10, .16, .30, .5), (900, 2600, 700, 1900, 150)); x = saw(f, t) * .35 + filt(noise(d, 11), 'bandpass', (700, 5000)) * .9; return v * filt(x, 'bandpass', (300, 6500)) * np.interp(t, (0, .02, .12, .15, .28, .5), (0, 1, .9, .35, 1, 0)) * (1 + .4 * np.sin(PI2 * 38 * t))
def trombone(v=1., k=0): # wah wah waaah, k skips the first notes
    o = []
    for n, d in (('A#3', .32), ('A3', .32), ('G#3', .32), ('G3', 1.1))[k:]: t = tt(d); f = hz(n) * (1 + (.035 * np.sin(PI2 * 5.5 * t) if d > 1 else 0)); w = .5 + .5 * np.sin(np.pi * np.minimum(t / d, 1)); x = saw(f, t) + .5 * saw(f * 1.003, t, .4); o.append((filt(x, 'lowpass', 700) * (1 - w) + filt(x, 'lowpass', 1900) * w) * env(len(t), .03, 99, 1, .08))
    return v * .6 * np.concatenate(o)
def riser(d=1.2, v=1.): t = tt(d); u = t / d; return v * (.35 * saw(180 * 2 ** (u * 2.4), t) * u ** 2 + filt(noise(d, 12), 'highpass', 1800) * u ** 2.4 * .5)
def crack(v=1.): # ice
    r = rngs('ice'); x = np.zeros(N(.9)); 
    for i in range(26): a = r.uniform(0, .5) ** 1.4; q = tt(.12); f = r.uniform(2200, 7800); b = np.sin(PI2 * f * q) * np.exp(-q * r.uniform(30, 90)) * r.uniform(.1, .5); i0 = N(a); x[i0:i0 + len(b)] += b[:len(x) - i0]
    return v * (x + .6 * filt(noise(.9, 13), 'highpass', 2500) * np.exp(-tt(.9) * 16))
def crickets(d, v=1.):
    t = tt(d); g = (np.sin(PI2 * 1.15 * t) > .1) * (.5 + .5 * np.sin(PI2 * 27 * t)); return v * .16 * np.sin(PI2 * 4350 * t) * g * env(len(t), .1, 99, 1, .2)
def wind(d, v=1.): t = tt(d); x = filt(noise(d, 14), 'bandpass', (220, 900)); return v * .7 * x * (.55 + .45 * np.sin(PI2 * .33 * t + 1)) * env(len(t), .4, 99, 1, .5)
def tick(v=1., hi=True): t = tt(.05); return v * np.sin(PI2 * (1900 if hi else 1300) * t) * np.exp(-t * 90)
def zap(v=1., d=.5): t = tt(d); f = 1500 * np.exp(-t * 5) + 130; return v * .7 * filt(np.tanh(2 * saw(f, t)) * (1 + .5 * np.sin(PI2 * 60 * t)), 'lowpass', 5500) * np.exp(-t * 5) * env(len(t), .003, 9, 1, .05)
def hum(d, v=1.): t = tt(d); u = t / d; return v * filt(saw(110 * (1 + .25 * u), t) * .5 + saw(111.3 * (1 + .25 * u), t, .3) * .5, 'lowpass', 1300) * env(len(t), .1, 99, 1, .1) * (.7 + .3 * np.sin(PI2 * 9 * t))
def bell(v=1.): return mixat(1.4, (0, ding('E5', .8 * v)), (.32, ding('C5', .9 * v)))
# ---- voices: a buzz through the mouth shapes of the vowels. pitch in Hz
VOW = {'a': (820, 1250, 2600), 'e': (520, 1850, 2550), 'i': (320, 2350, 3050), 'o': (480, 880, 2500), 'u': (340, 760, 2400), 'y': (330, 2100, 2900)}
def reson(x, f, bw): r = np.exp(-np.pi * bw / SR); a = [1, -2 * r * np.cos(PI2 * f / SR), r * r]; return run(x, [((1 - r) * np.sqrt(1 - 2 * r * np.cos(2 * PI2 * f / SR) + r * r), 0, 0, *a[1:])])
def say(words, pitch=330., rate=1., size=1., v=1., mood=0., k=0): # returns the sound. mood > 0 goes up at the end, < 0 goes down. size > 1: a bigger mouth
    r = rngs((words, k)); w = words.lower(); syl = []
    for c in w:
        if c in VOW: syl.append(c)
        elif c in ' ,.': syl.append(' ')
        elif c in 'stkpfhcxz' and syl and syl[-1] in VOW: syl.append('s')
    syl = [s for i, s in enumerate(syl) if not (s == ' ' and (i == 0 or syl[i - 1] == ' ')) and not (s in VOW and i and syl[i - 1] in VOW and r.random() < .75)] or ['a']; out = []; n = max(1, sum(s in VOW for s in syl)); q = 0; ph = 0.
    for s in syl:
        if s == ' ': out.append(np.zeros(N(.045 / rate))); continue
        if s == 's': d = .028 / rate; out.append(filt(noise(d, ('s', q)), 'highpass', 3500) * .42 * np.hanning(N(d))); continue
        d = r.uniform(.085, .115) / rate; t = tt(d); u = q / n; f = pitch * (1 + r.uniform(-.09, .11) + mood * (u - .4) * .5) * (1 + .07 * np.sin(np.pi * t / d)); q += 1
        p = ph + np.cumsum(f) / SR; ph = p[-1] % 1; g = p % 1; src = 1 - 2 * g; f1, f2, f3 = (x / size for x in VOW[s])
        y = reson(src, f1, 80) + reson(src, f2, 110) * 1.6 + reson(src, f3, 170) * 1.2; y = np.diff(y, prepend=0) * (1.05 + 1.2 * np.clip((size - .92) / .43, 0, 1)) + y * .17; y /= np.sqrt(np.mean(y ** 2)) + 1e-9; out.append(y * np.minimum(1, np.minimum(t / .012, (d - t) / .022)))
    y = np.concatenate(out); y = filt(y, 'highpass', 90); m = np.sqrt(np.mean(y[np.abs(y) > 1e-4] ** 2)) + 1e-9; return v * .20 * np.tanh(y / m * .9)
def laugh(pitch=120, v=1., n=6, size=1.35): # mwa ha ha
    o = []
    for i in range(n): o += [say('ha', pitch * (1.25 - .06 * i), .75, size, v, k=i), np.zeros(N(.035))]
    return np.concatenate(o)
def scream(pitch=520, d=.9, v=1.): t = tt(d); f = pitch * (1 + .25 * np.exp(-t * 6) - .25 * (t / d) ** 2 + .03 * np.sin(PI2 * 11 * t)); g = (np.cumsum(f) / SR) % 1; s = 1 - 2 * g; y = reson(s, 850, 90) + 1.5 * reson(s, 1350, 120) + 1.6 * reson(s, 2700, 200); y /= np.sqrt(np.mean(y ** 2)); return v * .22 * np.tanh(y) * env(len(t), .02, 99, 1, .15)
# ---- putting it together
def mixat(d, *ev):
    o = np.zeros(N(d))
    for a, x in ev: i = N(a); x = x[:max(0, len(o) - i)]; o[i:i + len(x)] += x
    return o
def smooth(x, k): c = np.cumsum(np.pad(x, (k // 2 + 1, k - k // 2), mode='edge')); return (c[k:] - c[:-k])[:len(x)] / k # the average of the k samples around each one
class Track:
    def __init__(s, dur): s.n = N(dur); s.mus, s.fx, s.vo = (np.zeros((s.n, 2), np.float32) for _ in range(3))
    def add(s, bus, t, x, v=1., pan=0.):
        i = N(t); 
        if i < 0: x, i = x[-i:], 0
        x = x[:max(0, s.n - i)]; b = getattr(s, bus); b[i:i + len(x), 0] += x * v * np.sqrt((1 - pan) / 2) * 1.414; b[i:i + len(x), 1] += x * v * np.sqrt((1 + pan) / 2) * 1.414
    def room(s, x, d=.35): # a small echo
        k = N(d); r = rngs('room'); ir = np.stack([r.normal(size=k) * np.exp(-np.arange(k) / SR * 14) for _ in range(2)], 1); ir[:, 0] = filt(ir[:, 0], 'lowpass', 5000); ir[:, 1] = filt(ir[:, 1], 'lowpass', 5000); ir /= np.sqrt((ir ** 2).sum(0)); n = 1 << int(np.ceil(np.log2(len(x) + k)))
        return np.stack([np.fft.irfft(np.fft.rfft(x[:, c], n) * np.fft.rfft(ir[:, c], n), n)[:len(x)] for c in (0, 1)], 1)
    def master(s, name, cuts=(), mv=.5, fv=.75, vv=1.8): # cuts: (from, to) where the music is silent. Voices push the music down.
        t = np.arange(s.n) / SR; m, f, v = s.mus, s.fx, s.vo # changed in place: a second copy of everything is a lot for a small computer
        for a, b in cuts: m *= (1 - np.clip(np.minimum((t - a) / .02, (b - t) / .02), 0, 1))[:, None]
        k = N(.05); duck = smooth(1 - .68 * np.clip(smooth(np.abs(v).max(1), k) / .08, 0, 1), 2 * k)
        fd = (1 - (1 - duck) * .6)[:, None]
        m *= mv * duck[:, None]; f *= fv * fd; v *= vv; x = m * .06; x += f * .14; x += v * .10; x = s.room(x); x += m; x += f; x += v; del m, f, v, s.mus, s.fx, s.vo, t, duck, fd; x = np.stack([filt(x[:, c], 'highpass', 28) for c in (0, 1)], 1)
        x = np.tanh(x * 1.15) / np.tanh(1.15) if np.abs(x).max() < 1 else np.tanh(x * .95); f = N(.05); x[-f:] *= np.linspace(1, 0, f)[:, None]; x /= max(1e-6, np.abs(x).max()) / .89
        raw = (np.clip(x, -1, 1) * 32767).astype('<i2').tobytes(); subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'loudnorm=I=-14:TP=-1.2:LRA=9', '-ar', str(SR), name], input=raw, check=True); return x
def seq(tr, t0, beat, notes, inst, v=1., pan=0., gate=.95, bus='mus', **kw): # 'C4:1 E4:.5 -:.5 C4+E4:2', lengths in beats
    d = 1.
    for k in notes.split():
        if ':' in k: k, d = k.split(':'); d = float(d)
        if k != '-':
            for n in k.split('+'): tr.add(bus, t0, inst(n, max(.05, d * beat * gate) if inst not in (pizz, marimba, box) else (1.2 if inst is box else .5), **kw), v, pan)
        t0 += d * beat
    return t0
def drums(tr, t0, beat, n, k='x...x...x...x...', s='....x.......x...', h='x.x.x.x.x.x.x.x.', c='', o='', v=1.): # n beats of a 16-step pattern
    for i in range(int(round(n * 4))):
        a = t0 + i * beat / 4 
        for p, f, w, pn in ((k, kick, .95, 0), (s, snare, .7, .05), (h, hat, .8, .3), (c, clap, .7, -.1), (o, lambda: hat(1, True), .7, -.3)):
            if p and p[i % len(p)] in 'xX': tr.add('mus', a, f(), v * w * (1 if p[i % len(p)] == 'X' or f is kick else .85), pn)
def hops(tr, t0, t1, rate, v=.5, f=190): # the sounds of hopping, in time with film.hop
    r = rngs(('h', t0))
    for i in range(int(np.ceil(t0 * rate - 1e-6)), int(t1 * rate) + 1):
        a = i / rate
        if t0 <= a < t1: tr.add('fx', a, boing(f * r.uniform(.92, 1.12)), v, r.uniform(-.2, .2)); tr.add('fx', a + .70 / rate, land(), v * .8)
def pops(tr, t0, n, gap, v=.30, f=480): # one for every word that appears
    for i in range(n): tr.add('fx', t0 + i * gap, pop(f * 2 ** ((i % 5) * 2 / 12)), v)
# ---- a new tune for every video. Everything is drawn from the seed: key, speed, chords, melody, instruments
STYLES = dict( # minor?, slowest, fastest beat, bass, chords, melody, kick, snare/clap, hat, open hat
    bounce=(0, 116, 134, 'tuba', 'pizz', ('marimba', 'box', 'kazoo'), ('x.......x.......', 'x.......x..x....'), ('....x.......x...',), ('x.x.x.x.x.x.x.x.', 'x..xx..xx..xx..x'), ''),
    silly=(0, 122, 146, 'tuba', 'pizz', ('kazoo', 'marimba'), ('x.....x.x.....x.', 'x...x...x...x...'), ('....x.......x...', '....x.....x.x...'), ('x.x.x.x.x.x.x.x.',), ''),
    chase=(1, 158, 178, 'bass', 'pluck', ('marimba', 'lead', 'pluck'), ('x...x...x...x...',), ('..x...x...x...x.', '....x.......x...'), ('xxxxxxxxxxxxxxxx', 'x.xxx.xxx.xxx.xx'), ''),
    trap=(1, 136, 152, 'sub', 'box', ('box', 'pluck', 'cow'), ('x.....x...x.....', 'x..x......x..x..', 'x.......x.x.....'), ('........x.......',), ('x.x.x.x.x.x.xxxx', 'x.xxx.x.x.x.x.xx', 'x.x.xxxxx.x.x.x.'), ''),
    house=(1, 121, 129, 'bass', 'organ', ('pluck', 'marimba', 'lead'), ('x...x...x...x...',), ('....x.......x...',), ('x.x.x.x.x.x.x.x.',), '..x...x...x...x.'),
    chip=(0, 138, 158, 'bass', 'lead', ('lead',), ('x...x...x...x...', 'x.....x.x.....x.'), ('....x.......x...',), ('x.x.x.x.x.x.x.x.',), ''),
    sneak=(1, 98, 116, 'pizz', 'marimba', ('pizz', 'marimba', 'cow'), ('x.........x.....', 'x...............'), ('........x.......', ''), ('..x...x...x...x.', 'x...x...x...x...'), ''),
    epic=(1, 94, 108, 'bass', 'brass', ('brass', 'lead'), ('x.....x.x.x.....', 'x..x..x...x..x..'), ('....x.......x..x',), ('x.x.x.x.x.x.x.x.',), ''),
    lofi=(0, 84, 94, 'sub', 'box', ('box', 'marimba'), ('x......xx.......', 'x.....x...x.....'), ('....x.......x...',), ('x.x.x.xxx.x.x.x.',), ''))
CHORDS = ((0, 4, 5, 3), (0, 3, 4, 3), (5, 3, 0, 4), (0, 5, 3, 4), (3, 4, 0, 5), (0, 2, 3, 4), (5, 4, 3, 4), (0, 3, 0, 4))
_note = {}
def play(inst, n, d, **k): # the same note is only worked out once
    q = (inst, n, round(d, 2), tuple(k.items()))
    if q not in _note: _note[q] = globals()[inst](n, d, **k)
    return _note[q]
class Tune:
    def __init__(s, style, seed):
        r = rngs(('tune', style, seed)); s.r, s.style = r, style; mi, lo, hi, s.bass, s.chord, mel, k, sn, h, s.open = STYLES[style]; s.bpm = int(r.integers(lo, hi + 1)); s.beat = 60 / s.bpm; s.mel = mel[r.integers(len(mel))]
        s.key = 57 + int(r.integers(-5, 6)); s.scale = (0, 2, 3, 5, 7, 8, 10) if mi else (0, 2, 4, 5, 7, 9, 11); s.prog = CHORDS[r.integers(len(CHORDS))]; s.k, s.sn, s.h = k[r.integers(len(k))], sn[r.integers(len(sn))], h[r.integers(len(h))]
        def motif(): # a bar of melody: (when in half beats, how long, step of the chord)
            t, o, last = 0, [], int(r.integers(0, 3))
            while t < 8:
                d = int(r.choice((1, 1, 2, 2, 3, 4) if style not in ('chase', 'chip') else (1, 1, 1, 2, 2)))
                if r.random() > (.45 if style in ('trap', 'sneak', 'lofi', 'epic') else .24): last = int(np.clip(last + r.integers(-2, 3), -1, 6)); o.append((t, min(d, 8 - t), last))
                t += d
            return o
        s.A, s.B = motif(), motif()
    def tone(s, deg, octv=0): return s.key + 12 * (octv + deg // 7) + s.scale[deg % 7]
    def chordtones(s, d): return [s.tone(d + k) for k in (0, 2, 4)]
    def add(s, tr, t0, t1, v=1., start=0): # plays from t0 to t1, builds up as it goes
        b = s.beat; n = int(np.ceil((t1 - t0) / (4 * b))) + 1; r = s.r; low = -2 if s.bass in ('bass', 'tuba') else -1 if s.bass == 'pizz' else -2
        def put(t, x, vol, pan=0.):
            if t < t1 - .02: x = x[:max(1, N(t1 - t))]; k = min(len(x), N(.012)); x = x.copy(); x[-k:] *= np.linspace(1, 0, k); tr.add('mus', t, x, vol * v, pan)
        for i in range(n):
            a = t0 + i * 4 * b; d = s.prog[(i + start) % 4]; full = i >= 1 or n < 4; last = i % 4 == 3; ch = s.chordtones(d)
            pat = {'tuba': ((0, .9, 0), (1, .9, 4), (2, .9, 0), (3, .9, 4)), 'bass': tuple((q / 2, .42, 0 if q % 4 else 0 if q else 0) for q in range(8)) if s.style in ('chase', 'chip') else ((0, .7, 0), (.75, .2, 0), (1.5, .45, 4), (2, .45, 0), (2.75, .2, 0), (3.5, .45, 2)) if s.style != 'house' else ((.5, .4, 0), (1.5, .4, 0), (2.5, .4, 0), (3.5, .4, 4)), 'sub': ((0, 1.4, 0), (2.5, 1.2, 0)) if i % 2 == 0 else ((0, 1.4, 0), (1.5, .6, 4), (2.5, 1.2, 0)), 'pizz': ((0, .5, 0), (1.5, .5, 4), (2, .5, 0), (3, .5, 2))}[s.bass]
            for q, l, st in pat: put(a + q * b, play(s.bass, s.tone(d + st, low), max(.1, l * b)), dict(tuba=.95, bass=.52, sub=.8, pizz=1.)[s.bass])
            if full or s.style in ('bounce', 'silly', 'lofi'):
                for q in ((.5, 1.5, 2.5, 3.5) if s.chord in ('pizz', 'organ') else (0, 1.5, 3) if s.chord in ('pluck', 'lead') else (0,) if s.chord in ('brass',) else (0, 2)):
                    for j, m in enumerate(ch): put(a + q * b, play(s.chord, m + (12 if s.chord in ('box', 'marimba') else 0), {'pizz': .4, 'organ': .3 * b, 'brass': 1.6 * b, 'lead': .18, 'box': 1.2, 'marimba': .45, 'pluck': .3}[s.chord]), dict(pizz=.34, organ=.62 if j == 0 else 0, brass=.34, lead=.16, box=.24, marimba=.3, pluck=.26)[s.chord] if s.chord != 'organ' else .30, -.22 + .12 * j)
            if full: # the melody: A A B A
                for q, l, st in (s.B if i % 4 == 2 else s.A):
                    up = 1 if s.mel in ('box', 'marimba', 'lead', 'pluck', 'cow') else 0; m = s.tone(d + (st if s.style in ('chase', 'chip') else (0, 2, 4, 7, 9, 11, 14, -3)[st]), up); m -= 12 * (m > 88); ln = max(.12, l * b / 2 * .92); put(a + q * b / 2, play(s.mel, m, ln if s.mel in ('lead', 'kazoo', 'brass') else {'box': 1.2, 'marimba': .45, 'pluck': .3, 'pizz': .5, 'cow': .3}[s.mel]), dict(box=.55, marimba=.62, lead=.32, pluck=.55, pizz=.8, cow=.3, kazoo=.26, brass=.42)[s.mel], .15)
            for st in range(16):
                q = a + st * b / 4; hit = lambda p: p and p[st] in 'xX'; fill = last and st >= 12 and full
                if hit(s.k) or (fill and st in (12, 14)): put(q, _drum('kick'), .8)
                if hit(s.sn) or (fill and st in (13, 15)): put(q, _drum('clap' if s.style in ('trap', 'house') else 'snare'), .55, .05)
                if hit(s.h) and (full or st % 4 == 0): put(q, _drum('hat'), .5 if st % 2 == 0 else .36, .28)
                if hit(s.open) and full: put(q, _drum('open'), .42, -.28)
            if i % 4 == 0 and i: put(a, _drum('crash'), .32, .2)
@functools.lru_cache(maxsize=None)
def _drum(k): return hat(1., True) if k == 'open' else globals()[k]()
def test(): # one of each, nothing may be silent, broken or far too loud
    fs = dict(kick=kick(), snare=snare(), clap=clap(), hat=hat(), tom=tom(), crash=crash(), bass=bass('E2', .3), sub=sub('E1', .5), tuba=tuba('E2', .3), pizz=pizz('E4'), marimba=marimba('E4'), box=box('E5'), pluck=pluck('E4'), lead=lead('E4', .4), kazoo=kazoo('E4', .4), cow=cow('E4'), brass=brass('E3', .5), pad=pad(('C4', 'E4', 'G4'), 1), organ=organ(('C4', 'E4'), .4), whoosh=whoosh(), pop=pop(), boing=boing(), land=land(), splash=splash(), drip=drip(), sizzle=sizzle(), boom=boom(), ding=ding(), coin=coin(), scratch=scratch(), trombone=trombone(), riser=riser(), crack=crack(), crickets=crickets(2), wind=wind(2), tick=tick(), zap=zap(), hum=hum(1), bell=bell(), say=say('hey bestie'), sun=say('peekaboo', 120, .8, 1.35), laugh=laugh(), scream=scream())
    for k, x in fs.items():
        S = np.abs(np.fft.rfft(x * np.hanning(len(x)))); f = np.fft.rfftfreq(len(x), 1 / SR); c = (S * f).sum() / S.sum(); print(f'{k:9s} {len(x)/SR:5.2f}s peak {np.abs(x).max():.2f} rms {np.sqrt((x**2).mean()):.3f} centre {c:6.0f} Hz strongest {f[S.argmax()]:6.0f} Hz'); assert np.isfinite(x).all() and .02 < np.abs(x).max() < 3, k
if __name__ == '__main__': test()
