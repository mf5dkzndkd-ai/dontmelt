# Drawing: block models in 3D (blocks.c does the heavy part), then words and stickers on top. Pictures are 1080x1920x3 bytes, RGB.
import os, re, ctypes, functools, platform
import numpy as np, cv2
from math import pi, sin, cos, sqrt, atan2, exp, hypot
HERE = os.path.dirname(os.path.abspath(__file__)); W, H, FPS = 1080, 1920, 30
cv2.setNumThreads(1)
def lib():
    if platform.machine() in ('aarch64', 'arm64'): f = 'arm'
    else: cpu = open('/proc/cpuinfo').read(); f = 'new' if all(re.search(rf'\b{k}\b', cpu) for k in ('avx2', 'fma', 'bmi2')) else 'old'
    return ctypes.CDLL(os.path.join(HERE, f'blocks-{f}.so'))
_lib = lib(); _lib.string.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_double)
F = lambda a: np.ascontiguousarray(a, np.float32); fp = lambda a: a.ctypes.data_as(ctypes.c_void_p)
MOST = _lib.limits(2)

# ---------------------------------------------------------------- numbers
def slow(t): return int(t * 8) / 8 # for small movements far away: eight pictures a second are enough, the others are free
def clamp(v, a=0., b=1.): return max(a, min(b, v))
def ease(t): t = clamp(t); return t * t * (3 - 2 * t)
def out(t): t = clamp(t); return 1 - (1 - t) ** 3
def inn(t): t = clamp(t); return t ** 3
def back(t, s=1.9): t = clamp(t) - 1; return 1 + t * t * ((s + 1) * t + s)
def lerp(a, b, t): return a + (b - a) * t
def lerp3(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
def seg(t, a, b): return clamp((t - a) / (b - a))
def key(t, *ks, f=ease): # ((time, value), ...), smooth between them
    if t <= ks[0][0]: return ks[0][1]
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t <= b: u = f((t - a) / (b - a)); return lerp3(x, y, u) if isinstance(x, (tuple, list)) else lerp(x, y, u)
    return ks[-1][1]
def rgb(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) / 255 for i in (0, 2, 4)], np.float32)
def col(c): return tuple((int(c.lstrip('#')[i:i+2], 16) / 255) ** 2.2 for i in (0, 2, 4)) if isinstance(c, str) else tuple(c)
def mixc(a, b, t): return ''.join(f'{int(round(lerp(int(a[i:i+2], 16), int(b[i:i+2], 16), t))):02x}' for i in (0, 2, 4))
def rotv(r):
    a = float(np.linalg.norm(r))
    if a < 1e-6: return np.eye(3)
    x, y, z = np.array(r) / a; c, s = cos(a), sin(a); C = 1 - c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, c+y*y*C, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])
def A(x=0, y=0, z=0): # turns, in the same order as the game
    cx, sx, cy, sy, cz, sz = cos(x), sin(x), cos(y), sin(y), cos(z), sin(z)
    return np.array([[cy*cz, -cy*sz, sy], [cx*sz+sx*sy*cz, cx*cz-sx*sy*sz, -sx*cy], [sx*sz-cx*sy*cz, sx*cz+cx*sy*sz, cx*cy]])
def M(t=(0, 0, 0), r=None):
    m = np.eye(4); m[:3, 3] = t
    if r is not None: m[:3, :3] = r
    return m
def about(p, m): return M(p) @ m @ M([-v for v in p])

# ---------------------------------------------------------------- blocks. A picture is a table with one row per block
def B(size, pos, c, r=None, type=0, mat=0, emit=0., gloss=.22, bevel=.045, alpha=1.):
    r = np.eye(3) if r is None else r
    return np.array([type, mat, 0, size[0]/2, size[1]/2, size[2]/2, *r.flatten(), *pos, *col(c), emit, gloss, bevel, alpha], np.float32)
def rows(*l):
    l = [np.atleast_2d(x) for x in l if x is not None and len(x)]
    return np.concatenate(l) if l else np.zeros((0, 25), np.float32)
def move(rw, m, s=1.):
    if len(rw) == 0: return rw
    o = rw.copy(); R = m[:3, :3]
    o[:, 6:15] = np.einsum('ij,njk->nik', R, rw[:, 6:15].reshape(-1, 3, 3)).reshape(-1, 9)
    o[:, 15:18] = (rw[:, 15:18] * s) @ R.T + m[:3, 3]; o[:, 3:6] *= s; o[:, 23] *= s; return o
def squash(rw, sc, base=(0, 0, 0)):
    if len(rw) == 0: return rw
    o = rw.copy(); sc = np.array(sc); b = np.array(base); R = rw[:, 6:15].reshape(-1, 3, 3)
    o[:, 15:18] = (rw[:, 15:18] - b) * sc + b; o[:, 3:6] *= np.sqrt(np.einsum('nij,i->nj', R ** 2, sc ** 2)); return o
def paint(rw, c, emit=None): # one color for everything
    o = rw.copy(); o[:, 18:21] = col(c)
    if emit is not None: o[:, 21] = emit
    return o
def _parse(f):
    res, cur = {}, None
    for ln in open(os.path.join(HERE, 'data', f), encoding='utf-8'):
        ln = ln.rstrip('\r\n'); m = re.match(r'(SKIN|SUN|ICE|ASSET|MAP) (.+)', ln)
        if m: cur = res.setdefault(m[1] + ' ' + m[2], []); continue
        p = ln.split(','); al = 1.
        if len(p) < 10: continue
        if p[-1].startswith('t'): al = 1 - float(p.pop()[1:])
        v = [float(x) for x in p[4:]]; r = rotv(v[6:9]) if len(v) > 6 else np.eye(3); mt = int(p[2]); big = max(v[:3]) > 8
        cur.append((p[0], B(v[:3], v[3:6], p[3], r, int(p[1]), 0 if mt in (1, 8, 9) else mt, 1.7 if mt == 1 else 0., .5 if mt in (4, 8, 9) else .1 if big else .22, .1 if big else .05, al)))
    return res
RAW = {**_parse('models.txt'), **_parse('maps.txt')}
def model(name): return rows(*[r for _, r in RAW[name]])
def _center(m): lo, hi = m[:, 15:18].min(0), m[:, 15:18].max(0); return move(m, M(-(lo + hi) / 2))
CRY, FLK, HEART = (_center(model('ASSET ' + k)) for k in ('Crystal', 'Snowflake', 'Heart')); FREEZER = model('ASSET Freezer')
SNOW, COAL, WHITE = 'f0f6ff', '1a1a22', 'ffffff'

# ---------------------------------------------------------------- snowmen: b base, m middle, h head, l r arms
PIV = dict(b=(0, -3.2, 0), m=(0, -1.15, 0), h=(0, .2, 0), l=(-1.25, -.05, 0), r=(1.25, -.05, 0))
def _near(a, b): return all(abs(x * 2 - y) < .012 for x, y in zip(a, b))
class Snowman:
    def __init__(s, skin='Classic'):
        s.skin, s.parts = skin, {k: [] for k in 'bmhlr'}; s.eyes, s.mouth, s.nose, s.blush = [], [], [], []
        for p, r in RAW['SKIN ' + skin]:
            h = r[3:6]
            if p == 'h' and r[17] < -1.0:
                if _near(h, (.345, .527, .12)) or _near(h, (.498, .351, .11)) or _near(h, (.153, .156, .06)): s.eyes.append(r); continue
                if _near(h, (.144, .146, .1)): s.mouth.append(r); continue
                if _near(h, (.326, .176, .06)): s.blush.append(r); continue
                if any(_near(h, q) for q in ((.441, .404, .42), (.316, .29, .42), (.192, .176, .42))): s.nose.append(r); continue
            s.parts[p].append(r)
        s.parts = {k: rows(*v) for k, v in s.parts.items()}; s.plain = len(s.eyes) >= 4 # has the usual face, so it can make other faces
        lo = min((v[:, 16] - np.einsum('nj,nj->n', np.abs(v[:, 9:12]), v[:, 3:6])).min() for v in s.parts.values()); s.top = max((v[:, 16] + np.einsum('nj,nj->n', np.abs(v[:, 9:12]), v[:, 3:6])).max() for v in s.parts.values()) + 3.2
        s.face0 = rows(*s.eyes, *s.mouth, *s.nose, *s.blush)
    def draw(s, pos=(0, 0, 0), yaw=0., scale=1., pose=None, face=None, sq=None, lean=None): # pos is on the ground
        P = {k: about(PIV[k], pose[k]) if pose and k in pose else np.eye(4) for k in 'bmhlr'}; J = {'b': P['b']}; J['m'] = J['b'] @ P['m']; J['h'] = J['m'] @ P['h']; J['l'] = J['m'] @ P['l']; J['r'] = J['m'] @ P['r']
        fc = s.face0 if face is None or not s.plain else face
        o = rows(*[move(rows(s.parts[k], fc) if k == 'h' else s.parts[k], J[k]) for k in 'bmhlr'])
        if sq is not None: o = squash(o, sq, (0, -3.2, 0))
        return move(o, M((pos[0], pos[1] + 3.2 * scale, pos[2]), A(0, yaw, 0) if lean is None else A(0, yaw, 0) @ lean), scale)
@functools.lru_cache(maxsize=None)
def who(skin): return Snowman(skin)
def reach(side, x, y, z): # an arm that ends at this spot. side -1 left, 1 right
    rest, want = np.array([side*.79, -1.155, 0]), np.array([side*x, y, z]) - np.array([side*1.25, -.05, 0]); L = np.linalg.norm(rest); u = want / np.linalg.norm(want); a = rest / L; v = np.cross(a, u); c = float(a @ u); n = np.linalg.norm(v)
    return M(want - u * L, np.eye(3) if n < 1e-6 else rotv(v / n * atan2(n, c)))
# ---- how they move. Each gives (height, stretch, joints)
def hop(t, rate=2.4, amp=1.25, hold=0):
    p = (t * rate) % 1; air = .68; q = clamp(p / air); y = amp * 4 * q * (1 - q); land = clamp(1 - abs(p - .84) / .16); up = clamp(1 - q * 3) if p < air else 0
    sy = 1 - .17 * land + .10 * up; sq = (1 + .10 * land - .05 * up, sy, 1 + .10 * land - .05 * up); lag = .16 * cos(p * 2 * pi); arm = 4 * q * (1 - q)
    if hold: l, r = reach(-1, .55, -.35 + .12 * lag, -1.5), reach(1, .55, -.35 + .12 * lag, -1.5)
    else: l, r = M((0, 0, 0), A(.3 * lag, 0, -.35 - arm * .9)), M((0, 0, 0), A(.3 * lag, 0, .35 + arm * .9))
    return y, sq, {'b': M((0, 0, 0), A(-.10, 0, 0)), 'm': M((0, -.05 * land, 0), A(-.05 + .05 * lag, 0, 0)), 'h': M((0, -.08 * land + .04 * up, 0), A(.05 * lag, 0, 0)), 'l': l, 'r': r}
def idle(t, sp=1.): b = sin(t * 2.6 * sp); return 0, (1 - .012 * b, 1 + .022 * b, 1 - .012 * b), {'h': M((0, .02 * b, 0), A(.03 * b, .06 * sin(t * 1.1), 0)), 'l': M((0, 0, 0), A(0, 0, -.08 - .06 * b)), 'r': M((0, 0, 0), A(0, 0, .08 + .06 * b))}
def dance(t, bpm=124, kind=0):
    b = t * bpm / 60; q = abs(sin(b * pi)); y = .55 * q; tw = sin(b * pi); k = kind % 5
    if k == 0: l, r = M((0, .05, 0), A(0, 0, -2.2 - .5 * tw)), M((0, .05, 0), A(0, 0, 2.2 - .5 * tw))
    elif k == 1: l, r = M((0, 0, 0), A(1.2 + .6 * tw, 0, -.3)), M((0, 0, 0), A(1.2 - .6 * tw, 0, .3))
    elif k == 2: l, r = M((0, .05, 0), A(0, 0, -.8 - 1.5 * max(0, tw))), M((0, .05, 0), A(0, 0, .8 + 1.5 * max(0, -tw)))
    elif k == 3: l, r = reach(-1, .7, .3 + .5 * tw, -1.3), reach(1, .7, .3 - .5 * tw, -1.3)
    else: l, r = M((0, .05, 0), A(0, 0, -2.6)), M((0, .05, 0), A(0, 0, .5)) if int(b) % 2 else M((0, .05, 0), A(0, 0, 2.6))
    if k == 4 and not int(b) % 2: l = M((0, .05, 0), A(0, 0, -.5))
    return y, (1 + .07 * (1 - q), 1 - .10 * (1 - q), 1 + .07 * (1 - q)), {'b': M((0, 0, 0), A(0, .25 * tw, .05 * tw)), 'm': M((.1 * tw, 0, 0), A(0, .15 * tw, -.10 * tw)), 'h': M((0, 0, 0), A(.05, 0, .16 * tw)), 'l': l, 'r': r}
def shake(t, a=.05, r=31): return a * sin(t * r * 2.2), a * .6 * cos(t * r * 1.82)
def panic(t):
    dx, dy = shake(t, .03); return abs(sin(t * 14)) * .10, (1, 1, 1), {'h': M((dx, .08 + dy, 0), A(.12, dx * 2, 0)), 'l': M((dx, .15, 0), A(0, 0, -2.3 + .25 * sin(t * 23))), 'r': M((dx, .15, 0), A(0, 0, 2.3 + .25 * sin(t * 25 + 1)))}
def cheer(t, k=1.): q = abs(sin(t * 7)); return .9 * q * k, (1, 1 + .05 * q, 1), {'l': M((0, .1, 0), A(0, 0, -2.5 + .3 * sin(t * 14))), 'r': M((0, .1, 0), A(0, 0, 2.5 + .3 * sin(t * 14)))}
def wave_(t): return {'r': M((0, .12, 0), A(0, 0, 1.75 + .5 * sin(t * 13)))}
CHEEKS = {'l': reach(-1, 1.06, .78, -.95), 'r': reach(1, 1.06, .78, -.95), 'h': M((0, .1, 0), A(.06, 0, -.03))}
HOLD = {'l': reach(-1, .55, -.35, -1.5), 'r': reach(1, .55, -.35, -1.5)}
def man(skin='Classic', pos=(0, 0, 0), yaw=0., act=None, face=None, pose=None, scale=1., lean=None, sq=None, lift=0., carry=None):
    y, q, p = act if act else (0, (1, 1, 1), {}); p = {**p, **(pose or {})}; q = tuple(a * b for a, b in zip(q, sq or (1, 1, 1))); at = (pos[0], pos[1] + (y + lift) * scale, pos[2])
    r = who(skin).draw(at, yaw, scale, p, face, q, lean); return r if carry is None else rows(r, move(carry, M(at, A(0, yaw, 0) if lean is None else A(0, yaw, 0) @ lean), scale))

# ---------------------------------------------------------------- faces. The front of the head is z = -1.05
def bar(w, h, x, y, z, c, tilt=0., d=.08, **k): return B((w, h, d), (x, y, z), c, A(0, 0, tilt), bevel=.03, **k)
def eyes(look=(0, 0), pupil=.3, lid=0., tilt=0., brow=None, y=1.32, size=1., head=SNOW, white=WHITE, gap=.52, wink=False):
    o = []
    for sd in (-1, 1):
        x, w, h = sd * gap * (1 + (size - 1) * .5), .74 * size, .86 * size
        if wink and sd == 1: o.append(bar(.62 * size, .14, x, y, -1.1, COAL)); continue
        w2, h2 = w - .13, h - .13; px, py = x + look[0] * (w2 - pupil) / 2 * .8, y + look[1] * (h2 - pupil * 1.15) / 2 * .8
        o += [bar(w, h - .16*size, x, y, -1.085, COAL), bar(w - .16*size, h, x, y, -1.086, COAL), bar(w2, h2 - .14*size, x, y, -1.12, white, gloss=.4), bar(w2 - .14*size, h2, x, y, -1.121, white, gloss=.4)]
        o += [bar(pupil, pupil * .8, px, py, -1.16, COAL), bar(pupil * .72, pupil * 1.12, px, py, -1.161, COAL), bar(pupil * .3, pupil * .3, px - pupil * .2, py + pupil * .28, -1.2, WHITE)]
        if lid > 0: t = sd * tilt; hh = h * lid + .1; o += [bar(w + .06, hh, x, y + h/2 + .06 - hh/2, -1.19, head, t), bar(w + .04, .09, x, y + h/2 + .05 - hh, -1.2, COAL, t)]
        if brow: o.append(bar(.78 * size, .17, x, y + h/2 + brow[0], -1.13, COAL, sd * brow[1], .12))
    return rows(*o)
def carrot(dy=0., k=1.): return rows(*[B((w*k, w*.9*k, .42), (0, 1.06 - i*.03 + dy, -.85 - i*.37), 'ff821e') for i, w in ((1, .46), (2, .33), (3, .2))])
def dots(pts, y=.72, w=.15): return rows(*[B((w, w, .1), (x, y + yy, -1.07), COAL, bevel=.03) for x, yy in pts])
def smile(y=.72): return dots(((-.46, .1), (-.25, -.03), (0, -.08), (.25, -.03), (.46, .1)), y)
def wavy(y=.74): return dots(((-.48, -.05), (-.29, .06), (-.1, -.05), (.1, .06), (.29, -.05), (.48, .06)), y)
def smirk(y=.74): return dots(((-.3, -.07), (-.1, -.06), (.1, -.01), (.3, .07), (.46, .17)), y)
def mouth(w=.8, h=.5, y=.72, low=False):
    o = [bar(w, h - .14, 0, y, -1.08, '3a0d18'), bar(w - .16, h, 0, y, -1.081, '3a0d18')]
    if h > .3: o.append(bar(w * .56, h * .32, 0, y - h/2 + h*.2, -1.1, 'ff6f86'))
    o.append(bar(w - .22, min(.13, h*.3), 0, y + h/2 - .1, -1.11, WHITE)); 
    if low: o.append(bar(w - .22, min(.12, h*.3), 0, y - h/2 + .1, -1.11, WHITE))
    return rows(*o)
def cheeks(c='ffa0af', y=.98): return rows(*[bar(.34, .19, sd*.92, y, -1.06, c, d=.05) for sd in (-1, 1)])
def drop(p, s=.3, c='6fd0ff'): return rows(B((s, s, s), p, c, type=1, gloss=.9), B((s*.55, s*.55, s*.5), (p[0], p[1] + s*.42, p[2]), c, A(0, 0, pi/4), gloss=.9))
def _happy(y=1.3): return rows(*[bar(.36, .13, sd*.5 + e*.12, y, -1.1, COAL, -e*.75) for sd in (-1, 1) for e in (-1, 1)])
def SCARED(look=(0, 0), m=.5, blink=0, sweat=True): return rows(eyes(pupil=.2, size=1.1, y=1.40, look=look, brow=(.15, -.45), lid=blink), carrot(0, .92), mouth(.86, m, .68, low=True), cheeks('ffa0af', .92), rows(drop((1.36, 1.9, -.7), .36), drop((-1.4, 1.55, -.7), .28)) if sweat else None)
def HAPPY(talk=0.): return rows(_happy(1.36), carrot(), mouth(.8, .3 + .3 * talk, .72) if talk >= 0 else smile(), cheeks())
def SAD(tears=1, look=(0, -.5)): return rows(eyes(pupil=.38, size=1.06, y=1.42, look=look, lid=.24, tilt=-.34), carrot(.05, .8), dots(((-.40, -.14), (-.21, .02), (0, .08), (.21, .02), (.40, -.14)), .76), *([B((.24, .56, .1), (x, .84, -1.13), '58c4ff', gloss=.9) for x in (-.72, .72)] if tears else []))
def MAD(look=(0, 0), talk=0.): return rows(eyes(pupil=.3, size=1.06, y=1.40, look=look, lid=.30, tilt=.34, brow=(.0, .42)), carrot(0, .92), mouth(.8, .22 + .35 * talk, .70, low=True), cheeks('ff6a5a', .92))
def SMUG(): return rows(eyes(pupil=.32, y=1.38, look=(.5, 0), lid=.45), carrot(), smirk(.74), cheeks())
def COOL(): return rows(*[B((.95, .62, .18), (sd*.55, 1.34, -1.2), '14141c', gloss=.8) for sd in (-1, 1)], B((.5, .16, .18), (0, 1.50, -1.2), '14141c', gloss=.8), *[B((.5, .09, .05), (sd*.55 - .12, 1.5, -1.3), 'e8f4ff', gloss=0) for sd in (-1, 1)], carrot(-.02, .95), smirk(.74), cheeks())
def DEAD(): return rows(*[bar(.6, .14, sd*.5, 1.36, -1.1 - .01*e, COAL, e*.78) for sd in (-1, 1) for e in (-1, 1)], carrot(0, .95), wavy(.72))
def calm(look=(0, 0), talk=0., blink=0): return rows(eyes(pupil=.36, y=1.38, look=look, lid=blink), carrot(), mouth(.6, .2 + .34 * talk, .72) if talk > .05 else smile(), cheeks())

# ---------------------------------------------------------------- the Sun. Its face looks along -z, the ball is 36 wide
def sun_face(kind='smile', look=(0, 0), open_=1., z=-18.2, talk=0., brow=None, squint=0.):
    o = []; k = COAL
    def b(w, h, x, y, c, t=0., d=2.4, dz=0., e=0.): o.append(B((w, h, d), (x, y, z - dz), c, A(0, 0, t), bevel=.35, emit=e))
    if kind == 'smile':
        for sd in (-1, 1): b(4.6, 8.5 * open_ + .6, sd*6, 4, k); b(2.6, 3, sd*6.6, -5, k)
        b(14, 3.4 + talk*5, 0, -7 - talk*1.6, k)
        if talk > .15: b(9, 1.8, 0, -8 - talk*3.6, 'c8324a', dz=.3)
    else: # the grin
        for sd in (-1, 1):
            b(5.4, 8.2 * (1 - squint) + .4, sd*6.3, 5, k); b(2., 2.6 * (1 - squint * .6), sd*6.3 + look[0]*1.4, 4.4 + look[1]*1.6, 'fff6d8', dz=.5, e=1.); b(9.5, 2.3, sd*6.4, 10.6 - squint*1.5, k, sd*(.42 if brow is None else brow), 3, .4)
        g = talk * 4.6
        for i in range(8):
            u = i - 3.5; q = abs(u) / 3.5; x, y = u*2.95, -9.0 + 4.6 * q*q; h = 6.9 - 2.5 * q*q; gg = g * (1 - q*q*.8); b(3.07, h + gg + 1.5, x, y - gg/2, k); b(2.54, h*.47, x, y + h*.255, 'fffdf2', dz=.6, e=.95); b(2.54, h*.40, x, y - gg - h*.27, 'fffdf2', dz=.6, e=.95)
        for sd in (-1, 1): b(2.3, 4.6, sd*12.9, -3.4, k, sd*-.5)
    return rows(*o)
PLAIN_SUNS = ('Sunny', 'Angry', 'Blue', 'Royal', 'VIPNova', 'Rainbow') # their faces can be swapped
@functools.lru_cache(maxsize=None)
def _sun(name):
    m = model('SUN ' + name); em = m[:, 21] > 0; ray = em & (np.abs(m[:, 17] - 4) < .1) & (m[:, 4] > 20); fc = ~em & (m[:, 17] < -15) & (m[:, 18] < .02); return m, em, ray, fc
def sun(name='Sunny', face=None, spin=0., glow=1.25, rays=1.): # the rays turn and pulse
    m, em, ray, fc = _sun(name); m = m.copy(); m[em, 21] = glow; r = m[ray].copy(); r[:, 4] *= rays; keep = ~ray
    if face is not None and name in PLAIN_SUNS: keep &= ~fc
    else: face = None
    return rows(m[keep], move(r, M((0, 0, 0), A(0, 0, spin))), face)

# ---------------------------------------------------------------- things
def puddle(pos, r=1., eyes_=None, hat=None, t=0., yaw=0., c='5fbcf5'):
    o = [B((2 * a * r, .18, 2 * b * r), (x * r, .06, z * r), c, A(0, f, 0), gloss=.9, bevel=.07) for a, b, x, z, f in ((3.0, 2.2, 0, 0, 0), (2.2, 2.9, .2, -.1, 0), (2.6, 1.6, .5, .7, .5), (1.0, .8, -3.2, -1.2, .3), (.7, .6, 3.0, -1.8, .2))]
    if hat is not None: o.append(hat)
    if eyes_ is not None: o.append(move(eyes_, M((0, -.18 + .06 * sin(t * 5), -.65 * r), A(.72, 0, 0) @ A(0, 0, .04 * sin(t * 3)))))
    return move(rows(*o), M(pos, A(0, yaw, 0)))
@functools.lru_cache(maxsize=None)
def hat_of(skin='Classic'): # what is on top of the head, standing on the floor. None if there is nothing
    h = who(skin).parts['h']; k = h[h[:, 16] > 2.05]; return move(k, M((0, -2.05, 0))) if len(k) else None
def on_puddle(skin): h = hat_of(skin); return None if h is None else move(h, M((0, .22, 1.0), A(.05, .25, .12)))
def water_eyes(look=(0, 0), blink=0., m=.0): return rows(eyes(pupil=.38, size=1.5, y=0, look=look, lid=blink, head='5fbcf5', gap=.62), bar(.6 + m * .4, .16 + m * .5, 0, -1.12 - m * .1, -1.0, '1a3a6a'))
def melting(skin, pos, yaw, u, t=0., face=None, r=1.): # u 0..1: from snowman to puddle
    v = ease(u); sq = (1 + .55 * v, max(.05, 1 - .97 * v), 1 + .55 * v); o = [puddle(pos, (.25 + .85 * out(u * 1.3)) * r, t=t, yaw=yaw)]
    if u < .97: o.append(man(skin, pos, yaw, ((0, sq, {'l': M((0, 0, 0), A(0, 0, -2.2 + v * 1.6)), 'r': M((0, 0, 0), A(0, 0, 2.2 - v * 1.6)), 'h': M((0, 0, 0), A(.1 + .3 * v, 0, .2 * sin(t * 9) * (1 - v)))})), face))
    return rows(*o)
def bits(seed, n, t, origin, speed=9, up=9, g=22, cols=('ffffff',), size=.35, life=1.6, emit=0.): # things flying apart
    if t < 0 or t > life: return None
    r = np.random.default_rng(seed); o = []
    for i in range(n):
        a = r.uniform(0, 2 * pi); s = speed * r.uniform(.3, 1); vy = up * r.uniform(.45, 1.1); z = size * r.uniform(.5, 1.2) * (1 - inn(t / life)); sp = r.uniform(-9, 9, 3)
        o.append(B((z, z, z), (origin[0] + cos(a) * s * t, max(origin[1] + vy * t - g * t * t / 2, origin[1] - 1.2), origin[2] + sin(a) * s * t), cols[i % len(cols)], A(*(sp * t)), gloss=.6, emit=emit))
    return rows(*o)
PARTY = ('ff4d6d', 'ffd23f', '4dd6ff', '7be04b', 'b06cff', 'ff9b3d')
def confetti(seed, n, t, box, fall=5.): # box: x0 x1 y0 y1 z0 z1
    r = np.random.default_rng(seed); o = []
    for i in range(n):
        x, y, z = r.uniform(box[0], box[1]), r.uniform(0, box[3] - box[2]), r.uniform(box[4], box[5]); f = fall * r.uniform(.7, 1.3); sp = r.uniform(-5, 5, 3)
        o.append(B((.42, .06, .3), (x + .6 * sin(t * 2 + i), box[2] + (y - f * t) % (box[3] - box[2]), z), PARTY[i % 6], A(*(sp * t + i)), gloss=.3))
    return rows(*o)

# ---------------------------------------------------------------- light and camera
def light(sd=(.5, .8, -.4), sc=(3., 2.7, 2.2), soft=.05, top=(.25, .45, .95), hor=(.75, .88, 1.05), bot=(.55, .6, .7), lobes=()):
    v = [*sd, *sc, soft, *top, *hor, *bot, len(lobes)]
    for d, c, s in lobes: v += [*d, *c, s]
    return F(v)
def camera(eye, at, fov=40, roll=0., shift=(0, 0)): return F([*eye, *at, fov * pi / 180, roll, *shift])
def shoot(rw, cam, lig, ex=.8, center=(0, 0, 0), radius=40., fog=((.42, .72, 1.12), 140, 420), glow=.55, rim=.28, sat=1.12, dark=.22): # draws the blocks. center, radius: the part of the world that gets shadows. dark: the edges of the picture
    rw, cam, lig = F(rw[:MOST]), F(cam), F(lig); o = np.empty((H, W, 3), np.uint8); g = np.empty((H // 4, W // 4, 3), np.float32); m = F([*fog[0], fog[1], fog[2], ex, *center, radius, rim, 1.2, sat, dark])
    e = _lib.raster(fp(rw), len(rw), fp(cam), fp(lig), W, H, fp(m), fp(o), fp(g)); assert e == 0, e
    if glow > 0 and g.max() > .05: far = cv2.GaussianBlur(cv2.resize(g, (W // 16, H // 16), interpolation=cv2.INTER_AREA), (0, 0), 3.4); screen(o, 1 - np.exp((cv2.GaussianBlur(g, (0, 0), 4) + cv2.resize(far, (W // 4, H // 4))) * (-glow * .5)))
    return o
def _up(a, like): return cv2.resize((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), like.shape[1::-1], interpolation=cv2.INTER_LINEAR)
def screen(img, a): _lib.lighten(fp(img), fp(_up(a, img)), img.size); return img # adds light. a is a small picture
def project(cam, p): # where a point of the world is in the picture: x, y, how far
    e = np.array(cam[:3], float); f = np.array(cam[3:6], float) - e; f /= np.linalg.norm(f); r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f); s, q = sin(cam[7]), cos(cam[7]); r, u = r * q + u * s, u * q - r * s
    d = np.array(p, float) - e; z = d @ f; tn = np.tan(cam[6] / 2); return ((d @ r / z / (tn * W / H) + cam[8]) * .5 + .5) * W, (.5 - (d @ u / z / tn + cam[9]) * .5) * H, z
def beam(img, cam, src, dst, r, amt=1., c=(1., .80, .25), top=.12): # a cone of light from the Sun to a circle on the ground. Things in front of it stay clear
    if amt <= 0: return img
    ring = [project(cam, (dst[0] + r * cos(a), dst[1], dst[2] + r * sin(a))) for a in np.linspace(0, 2 * pi, 26, endpoint=False)]; s = [project(cam, (src[0] + r * top * cos(a), src[1], src[2] + r * top * sin(a))) for a in np.linspace(0, 2 * pi, 10, endpoint=False)]
    if min(p[2] for p in ring + s) < .3: return img
    m = np.zeros((H // 4, W // 4), np.float32); hull = cv2.convexHull(np.array([(p[0] / 4, p[1] / 4) for p in ring + s], np.float32)); cv2.fillConvexPoly(m, np.clip(hull, -4000, 4000).astype(np.int32), .45); cv2.fillPoly(m, [np.clip(np.array([(p[0] / 4, p[1] / 4) for p in ring], np.float32), -4000, 4000).astype(np.int32)], 1.)
    m = cv2.GaussianBlur(m, (0, 0), 3.2); z = np.empty((H // 4, W // 4), np.float32); _lib.zbuf(W, H, fp(z)); zc = project(cam, dst)[2] - r * .9; m = (m * ((z == 0) | (z > zc)))[..., None] * amt; k = np.array(c, np.float32)
    cv2.multiply(img, _up(1 - m * (1 - k) * .55 - m * k * .38, img), img, scale=1 / 255); cv2.add(img, _up(m * k * .38, img), img); return img
def flash(img, a, c=(255, 255, 255)): return img if a <= 0 else cv2.addWeighted(img, 1 - clamp(a), np.full_like(img, c), clamp(a), 0, img)
def zoom(img, k=1., cx=.5, cy=.5, dx=0, dy=0, rot=0.): # punch in, or shake
    if abs(k - 1) < 1e-3 and abs(dx) < .5 and abs(dy) < .5 and not rot: return img
    c, s = cos(rot) * k, sin(rot) * k; x, y = cx * W, cy * H; return cv2.warpAffine(img, np.float32([[c, -s, x - c * x + s * y + dx], [s, c, y - s * x - c * y + dy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

# ---------------------------------------------------------------- lettering, from pictures of the game's own letters
class Font:
    def __init__(s):
        T = {'1': ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "64,54,57,59,53,53,60,58,21,46,53,49,73,60,65,53,69,53,49,61,61,65,83,62,57,54"), '2': ("abcdefghijklmnopqrstuvwxyz", "50,49,43,50,48,38,49,51,21,21,45,27,71,51,50,49,49,38,41,37,51,53,66,47,50,49"), '3': ("0123456789!?.,'\":;-+/&%()#", "51,34,51,51,49,44,47,47,49,47,22,43,20,20,17,36,20,20,36,44,44,62,70,32,32,63")}
        s.g, s.w = {}, {' ': 21.}; f = 1920 / 2286
        for k, (chars, ws) in T.items():
            im = cv2.imdecode(np.fromfile(os.path.join(HERE, 'data', f'g{k}.jpg'), np.uint8), 0).astype(np.float32) / 255; ch, cw = 1124 * f / 3, 2286 * f / 9
            for i, (c, w) in enumerate(zip(chars, ws.split(','))): x, y = int((i % 9) * cw), int(round((i // 9) * ch)); s.g[c] = im[y:y + int(ch) - 4, x:x + int(cw)]; s.w[c] = float(w)
        s.px, s.ox, s.base, s.cap = 240 * f, 20 * f, 193., 125.
        u = np.zeros_like(s.g['a']); y0, th = int(s.base + 14), 21; x0, x1 = int(s.ox + 4), int(s.ox + 44 * s.px / 100); cv2.line(u, (x0 + th // 2, y0 + th // 2), (x1, y0 + th // 2), 1., th, cv2.LINE_AA); s.g['_'], s.w['_'] = u, 50. # the game's letters have no underscore, so this one is drawn
        s.kern = {}
        for a, bs, v in (('T', 'acdegmnopqrsuvwxyz', -10), ('Y', 'acdegoq', -10), ('Y', 'mnprsuvwxyz', -6), ('V', 'acdegoqs', -8), ('W', 'acdegoqs', -5), ('F', 'acdegoqs', -7), ('L', 'TVY', -10), ('A', 'TVWY', -12), ('TVWY', 'A', -12), ('P', 'A', -7), ('A', 'vwy', -8), ('T', 'O', -5), ('f', 'f', -9), ('ft', 't', -8), ('K', 'O', -6), ('r', 'aeo', -3)):
            for p in a:
                for q in bs: s.kern[p + q] = v
    def width(s, t): return sum(s.w.get(c, 30) for c in t) + sum(s.kern.get(t[i:i+2], 0) for i in range(len(t) - 1))
    def mask(s, text, cap): # a soft-edged picture of a line, capitals this many pixels high
        k = cap / s.cap; u = s.px / 100 * k; pad = int(cap * .5) + 2; w = int(s.width(text) * u) + 2 * pad; h = int(cap * 1.7) + 2 * pad; o = np.zeros((h, w), np.float32); by = pad + cap * 1.35; x = pad
        for i, c in enumerate(text):
            if c in s.g:
                g = s.g[c]; gw = int(g.shape[1] * k) + 3; x0 = int(x - s.ox * k) - 1; q = cv2.warpAffine(g, np.float32([[k, 0, x - s.ox * k - x0], [0, k, by - s.base * k]]), (gw, h), flags=cv2.INTER_CUBIC if k > .6 else cv2.INTER_LINEAR)
                if k > 1.1: q = np.clip((q - .5) * min(k * 1.3, 4) + .5, 0, 1)
                a, b = max(0, x0), min(w, x0 + gw); o[:, a:b] = np.maximum(o[:, a:b], q[:, a - x0:b - x0])
            x += (s.w.get(c, 30) + s.kern.get(text[i:i+2], 0)) * u
        return o, pad, by
FONT = Font()
def text_w(s, cap): return FONT.width(s) * FONT.px / 100 * cap / FONT.cap
def stick(a): return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8) # a sticker: red, green, blue (already times how solid it is), how solid
@functools.lru_cache(maxsize=60)
def text(*a, **k): return stick(_text(*a, **k))
def _text(s, cap, fill=('ffffff', 'ffffff'), stroke='101c42', sw=8, outer=None, osw=0, shade=0): # outlined lettering as a sticker
    m0, p, by = FONT.mask(s, cap); pad = int(sw + osw + shade + 6); h, w = m0.shape[0] + 2 * pad, m0.shape[1] + 2 * pad; m = np.zeros((h, w), np.float32); m[pad:pad + m0.shape[0], pad:pad + m0.shape[1]] = m0
    g = np.clip((np.arange(h, dtype=np.float32)[:, None] - (pad + by - cap)) / cap, 0, 1); d = cv2.distanceTransform((m < .5).astype(np.uint8), cv2.DIST_L2, 5); st = np.maximum(np.clip(sw - d + .5, 0, 1), m); f = [rgb(c) for c in fill]; ci = f[0] * (1 - g[..., None]) + f[1] * g[..., None]; ci = np.broadcast_to(ci, (h, w, 3))
    o = np.zeros((h, w, 4), np.float32)
    def over(c, a): o[..., :3] = c * a[..., None] + o[..., :3] * (1 - a[..., None]); o[..., 3] = a + o[..., 3] * (1 - a)
    full = np.clip(sw + osw - d + .5, 0, 1) if outer else st
    if shade:
        sh = full.copy()
        for k in {1, max(1, shade // 3), max(1, 2 * shade // 3), shade}: sh = np.maximum(sh, np.vstack([np.zeros((k, w), np.float32), full[:-k]]))
        over(rgb(stroke) * .55, sh)
    if outer: over(rgb(outer), full)
    over(rgb(stroke), st); over(ci, m); return o
def blit(img, sp, cx, cy, scale=1., rot=0., alpha=1.): # the middle of the sticker goes to cx, cy
    ih, iw = img.shape[:2]; h, w = sp.shape[:2]
    if alpha <= 0 or scale <= .01: return img
    if rot == 0 and abs(scale - 1) < 4e-3: s, x0, y0 = sp, int(round(cx - w / 2)), int(round(cy - h / 2))
    else:
        c, q = cos(rot) * scale, sin(rot) * scale; nw, nh = int(abs(w * c) + abs(h * q)) + 3, int(abs(w * q) + abs(h * c)) + 3
        if scale < .55: k = max(scale * 1.4, .02); sp = cv2.resize(sp, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA); c, q = c / k, q / k; h, w = sp.shape[:2]
        s = cv2.warpAffine(sp, np.float32([[c, -q, nw / 2 - c * w / 2 + q * h / 2], [q, c, nh / 2 - q * w / 2 - c * h / 2]]), (nw, nh), flags=cv2.INTER_LINEAR); x0, y0 = int(round(cx - nw / 2)), int(round(cy - nh / 2)); h, w = nh, nw
    a, b, e, d = max(0, y0), min(ih, y0 + h), max(0, x0), min(iw, x0 + w)
    if a >= b or e >= d: return img
    s = np.ascontiguousarray(s); _lib.paste(fp(img), iw, ih, fp(s), w, h, x0, y0, int(clamp(alpha) * 256)); return img
STY = dict(w=(('ffffff', 'ffffff'), '101c42'), y=(('fff3a0', 'ffc21f'), '5a2300'), r=(('ffd0c8', 'ff4a4a'), '4a0614'), b=(('e8fbff', '6fd6ff'), '0c2a5e'), g=(('eaffc8', '7fe03a'), '123f12'), p=(('f3dcff', 'b978ff'), '2c0f5e'))
def label(img, s, x, y, size=60, style='w', scale=1., rot=0., alpha=1., sw=None, shade=None, fit=None): # one line of words
    if fit: size = max(12, min(size, int(size * fit / max(1, text_w(s, size)))))
    st = STY[style]; return blit(img, text(s, size, st[0], st[1], sw or max(5, int(size * .13)), None, 0, max(3, size // 14) if shade is None else shade), x, y, scale, rot, alpha)
def cap(img, t, words, y, size=92, style='w', t0=0., gap=0.09, t1=1e9, maxw=900, tilt=0., x=540, wob=0.): # words that pop up one by one: | makes a new line, *word* is yellow, ~word red
    if t < t0 or t > t1 + .12: return img
    lines = [l.split(' ') for l in words.split('|')]; sw = max(8, int(size * .115)); k = 0; outk = 1 - seg(t, t1, t1 + .12)
    fits = [min(1, maxw / max(1, sum(text_w(w.strip('*~'), size) for w in l) + size * .34 * (len(l) - 1))) for l in lines]; f = min(fits)
    for li, l in enumerate(lines):
        ws = [text_w(w.strip('*~'), size) for w in l]; sp = size * .34; tot = sum(ws) + sp * (len(l) - 1); xx = x - tot * f / 2; yy = y + (li - (len(lines) - 1) / 2) * size * 1.42 * f
        for w, ww in zip(l, ws):
            q = (t - t0 - k * gap) / .16; k += 1
            if q > 0: st = STY['y' if w.startswith('*') else 'r' if w.startswith('~') else style]; blit(img, text(w.strip('*~'), size, st[0], st[1], sw, None, 0, max(4, size // 14)), xx + ww * f / 2, yy, back(q, 2.4) * f * outk, tilt + (wob * sin(t * 9 + k) if wob else 0))
            xx += (ww + sp) * f
    return img
@functools.lru_cache(maxsize=200)
def _card(w, h, r, c, a, edge, ew): # a rounded box
    p = 6 + ew; q = np.zeros((h + 2 * p, w + 2 * p), np.uint8)
    def rr(g): m = np.zeros_like(q); x0, y0, x1, y1 = p - g, p - g, p + w + g, p + h + g; k = min(r + g, (y1 - y0) // 2, (x1 - x0) // 2); cv2.rectangle(m, (x0 + k, y0), (x1 - k, y1), 255, -1); cv2.rectangle(m, (x0, y0 + k), (x1, y1 - k), 255, -1); [cv2.circle(m, z, k, 255, -1, cv2.LINE_AA) for z in ((x0 + k, y0 + k), (x1 - k, y0 + k), (x0 + k, y1 - k), (x1 - k, y1 - k))]; return m.astype(np.float32)[..., None] / 255
    o = np.zeros((*q.shape, 4), np.float32)
    if ew: m = rr(ew) * a; o[..., :3] = rgb(edge) * m; o[..., 3:] = m
    m = rr(0) * a; g = np.linspace(1.08, .90, q.shape[0], dtype=np.float32)[:, None, None]; o[..., :3] = np.clip(rgb(c) * g, 0, 1) * m + o[..., :3] * (1 - m); o[..., 3:] = m + o[..., 3:] * (1 - m); return stick(o)
def card(img, x, y, w, h, c='14245a', a=.6, r=28, edge='ffffff', ew=0, scale=1.): return blit(img, _card(int(w), int(h), r, c, a, edge, ew), x, y, scale)
@functools.lru_cache(maxsize=120)
def _bub(s, size, c, fg, tail):
    ls = s.split('\n'); w = max(text_w(l, size) for l in ls); step = size * 1.45; bw, bh = int(w + size * 1.5), int(step * len(ls) + size * .75); T = 60; ww, hh = bw + 2 * T, bh + 2 * T; m = np.zeros((hh, ww), np.uint8); r = min(54, bh // 2)
    cv2.rectangle(m, (T + r, T), (T + bw - r, T + bh), 255, -1); cv2.rectangle(m, (T, T + r), (T + bw, T + bh - r), 255, -1); [cv2.circle(m, z, r, 255, -1, cv2.LINE_AA) for z in ((T + r, T + r), (T + bw - r, T + r), (T + r, T + bh - r), (T + bw - r, T + bh - r))]
    if tail: cx = int(ww / 2 + tail[0] * bw * .32); e = T + bh - 6 if tail[1] > 0 else T + 6; cv2.fillPoly(m, [np.array([(cx - 30, e), (cx + 30, e), (cx + int(tail[0] * 40), e + tail[1] * 50)], np.int32)], 255, cv2.LINE_AA)
    f = m.astype(np.float32) / 255; d = cv2.distanceTransform((f < .5).astype(np.uint8), cv2.DIST_L2, 5); st = np.maximum(np.clip(9 - d + .5, 0, 1), f); o = np.zeros((hh, ww, 4), np.float32); o[..., 3] = np.vstack([np.zeros((8, ww), np.float32), st[:-8]]) * .28
    o[..., :3] = rgb(fg) * st[..., None] + o[..., :3] * (1 - st[..., None]); o[..., 3] = st + o[..., 3] * (1 - st); o[..., :3] = rgb(c) * f[..., None] + o[..., :3] * (1 - f[..., None])
    for i, l in enumerate(ls):
        cy = T + bh / 2 + (i - (len(ls) - 1) / 2) * step; q = _text(l, size, (fg, fg), fg, 1); y0, x0 = int(cy - q.shape[0] / 2), int(ww / 2 - q.shape[1] / 2); ya, xa = max(0, y0), max(0, x0); yb, xb = min(hh, y0 + q.shape[0]), min(ww, x0 + q.shape[1]); z = q[ya - y0:yb - y0, xa - x0:xb - x0]; o[ya:yb, xa:xb] = z + o[ya:yb, xa:xb] * (1 - z[..., 3:])
    return stick(o)
def bubble(img, t, s, x, y, size=62, t0=0., t1=1e9, tail=(0, 1), c='ffffff', fg='16224a'): # something they say
    if t < t0 or t > t1 + .1: return img
    sp = _bub(s, size, c, fg, tail); k = min(1, 900 / sp.shape[1]); x = clamp(x, sp.shape[1] * k / 2 - 20, W - sp.shape[1] * k / 2 + 20); return blit(img, sp, x, y, k * back((t - t0) / .18, 2.2) * (1 - seg(t, t1, t1 + .1)))
@functools.lru_cache(maxsize=60)
def _flk(n, c, stroke, sw): # the Snowflake symbol
    S = 4; q = n * S; m = np.zeros((q, q), np.float32); z = q / 2
    for i in range(3):
        a = i * pi / 3; d, p = np.array([sin(a), cos(a)]), np.array([cos(a), -sin(a)]); L = q * .46; cv2.line(m, tuple(int(v) for v in z + d * L), tuple(int(v) for v in z - d * L), 1., int(q * .13), cv2.LINE_AA)
        for e in (-1, 1): k = z + d * L * .6 * e; cv2.line(m, tuple(int(v) for v in k + p * L * .38), tuple(int(v) for v in k - p * L * .38), 1., int(q * .11), cv2.LINE_AA)
    m = np.pad(cv2.resize(m, (n, n), interpolation=cv2.INTER_AREA), sw + 4); o = np.zeros((*m.shape, 4), np.float32); st = np.maximum(np.clip(sw - cv2.distanceTransform((m < .5).astype(np.uint8), cv2.DIST_L2, 5) + .5, 0, 1), m); o[..., :3] = rgb(stroke) * st[..., None]; o[..., 3] = st; o[..., :3] = rgb(c) * m[..., None] + o[..., :3] * (1 - m[..., None]); return stick(o)
def flake(img, x, y, n=60, scale=1., rot=0.): return blit(img, _flk(n, '9fe9ff', '0c2a5e', max(5, n // 9)), x, y, scale, rot)
def snowfall(img, t, n=46, v=1., seed=1):
    r = np.random.default_rng(seed)
    for i in range(n): z = r.uniform(.4, 1.6); x = (r.uniform(0, W) + 40 * sin(t * 1.4 + i)) % W; y = (r.uniform(0, H) + t * 210 * z * v) % (H + 40) - 20; cv2.circle(img, (int(x), int(y)), max(2, int(5 * z)), (242, 246, 255), -1, cv2.LINE_AA)
    return img
def speed(img, t, a=.5, n=26): # speed lines from the edges
    r = np.random.default_rng(int(t * 15) * 7 + 3); m = np.zeros((H // 4, W // 4), np.float32); cx, cy = W / 8, H / 8
    for i in range(n): an = r.uniform(0, 2 * pi); r0 = r.uniform(.62, .9) * 260; w = r.uniform(.006, .02); cv2.fillPoly(m, [np.array([(cx + cos(an) * r0, cy + sin(an) * r0), (cx + cos(an - w) * 420, cy + sin(an - w) * 420), (cx + cos(an + w) * 420, cy + sin(an + w) * 420)], np.int32)], 1., cv2.LINE_AA)
    return screen(img, np.repeat(m[..., None] * a, 3, 2))
def ring(img, x, y, r, t, c=(255, 60, 60), w=16): # a circle drawn round something, t 0..1
    if t > 0: cv2.ellipse(img, (int(x), int(y)), (int(r), int(r)), -90, 0, 360 * out(t), (255, 255, 255), w + 12, cv2.LINE_AA); cv2.ellipse(img, (int(x), int(y)), (int(r), int(r)), -90, 0, 360 * out(t), c, w, cv2.LINE_AA)
    return img
def timebar(img, u, y=1330, w=760): # u 1 -> 0
    u = clamp(u); card(img, 540, y, w, 34, '101c42', .85, 17, 'ffffff', 5)
    if u > .02: card(img, 540 - w / 2 + max(34, w * u) / 2, y, max(34, w * u), 34, mixc('ff3b3b', '7fe03a', clamp(u * 1.4 - .2)), 1., 17)
    return img
