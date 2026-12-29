# The videos. Each idea is a small show with its own rules; the seed decides who is in it, where, what happens and who wins.
import zlib, subprocess
from math import tan
from draw import *
from sound import *
from draw import _lib
GAME, OWNER, LINK = "DON'T MELT!", 'winningsmile_yaycool', 'https://www.roblox.com/games/122880377906634'
ICES, SKINS, SUNS, RARE = {}, {}, {}, {}
for _l in open(os.path.join(HERE, 'data', 'names.txt'), encoding='utf-8'):
    k, *v = _l.strip().split('|')
    if k == 'RARITY': RARE[v[0]] = v[1:]
    elif k == 'ICE': ICES[v[0]] = dict(name=v[1], price=int(v[2]), c=v[3], trim=v[4], skins=[])
    elif k == 'SUN': SUNS[v[0]] = dict(name=v[1], price=int(v[2]), body=v[3], rays=v[4])
    elif k == 'SKIN':
        SKINS[v[0]] = dict(name=v[1], rarity=v[2], ice=v[3] if v[3] in ICES else None, odds=int(v[4]) if v[4].isdigit() else None)
        if v[3] in ICES: ICES[v[3]]['skins'].append(v[0])
FREE = [k for k in SKINS if SKINS[k]['ice']] # what comes out of ice
STARS = [k for k in SKINS if SKINS[k]['rarity'] in ('Legendary', 'Mythic', 'Exclusive', 'VIP', 'Epic')]
def nm(s): return SKINS[s]['name'].upper()

# ---------------------------------------------------------------- places
SKY = dict(
    day=dict(sd=(-.45, .72, -.42), sc=(3.3, 2.8, 2.1), top=(.10, .36, 1.10), hor=(.50, .82, 1.25), bot=(.40, .50, .70)),
    sunset=dict(sd=(-.62, .50, -.45), sc=(3.9, 2.2, 1.2), top=(.24, .20, .62), hor=(1.35, .60, .42), bot=(.50, .42, .60)),
    dusk=dict(sd=(-.45, .66, -.50), sc=(2.7, 2.0, 2.3), top=(.09, .07, .42), hor=(.72, .32, .92), bot=(.38, .34, .62)),
    mint=dict(sd=(-.40, .74, -.42), sc=(3.0, 2.9, 2.3), top=(.04, .40, .62), hor=(.50, 1.02, .98), bot=(.36, .52, .58)))
MAPS = ('Frostvale Village', 'Candy Cane Lane', 'Winter Carnival', 'Frozen Castle', 'Penguin Harbor', 'Crystal Cavern')
def _ext(m): return np.einsum('nij,nj->ni', np.abs(m[:, 6:15].reshape(-1, 3, 3)), m[:, 3:6])
@functools.lru_cache(maxsize=None)
def place(name, r=17., front=13.): # a map with its middle cleared. The snow is at height 0
    m = move(model('MAP ' + name), M((0, -.99, 0))); e = _ext(m); hi = m[:, 16] + e[:, 1]
    near = (np.maximum(np.abs(m[:, 15]) - e[:, 0], 0) < r) & (m[:, 17] - e[:, 2] < front) & (m[:, 17] + e[:, 2] > -70) & (hi > .15) & (np.maximum(e[:, 0], e[:, 2]) < 30); m = m[~near]; return m[~((m[:, 17] < -18) & (m[:, 16] > .3))]
def sky_light(k, sd=None, soft=.03): s = SKY[k]; return light(sd or s['sd'], s['sc'], soft, s['top'], s['hor'], s['bot'])
def sky_fog(k, a=140, b=420): h = SKY[k]['hor']; return (tuple(x * .9 for x in h), a, b)
def studio(c1, c2, floor, t=0., z=20., y=8.): # a room with a sunburst on the wall
    return rows(B((160, 1, 90), (0, -.5, 0), floor, bevel=.1), B((160, 110, 1), (0, 40, z), c1, bevel=.1, gloss=.05), *[B((5.2, 78, .5), (0, y, z - .6 - .01 * (i % 2)), c2, A(0, 0, i * pi / 7 + t * .10), bevel=.05, gloss=.05) for i in range(7)], B((.5, 19, 19), (0, y, z - 1.0), c1, A(0, pi / 2, 0), type=2, gloss=.05))
def studio_light(ex=1.): return light((-.42, .74, -.62), (2.7 * ex, 2.55 * ex, 2.3 * ex), .05, (.50, .60, .95), (.70, .74, .90), (.55, .55, .68))
def pal(ice): i = ICES[ice]; return mixc(i['c'], 'ffffff', .30), i['c'], mixc(i['c'], 'ffffff', .62)

# ---------------------------------------------------------------- the same for every video: whose game it is
END = 3.0
def sixteen(img, x, y, s=1.): # the 16+ badge
    card(img, x, y, 104, 66, 'e0203a', 1., 22, 'ffffff', 6, s); return label(img, '16+', x, y, 40, 'w', s, sw=2, shade=1)
@functools.lru_cache(maxsize=1)
def _brand():
    a = np.zeros((H, W, 3), np.uint8); b = np.full_like(a, 255)
    for i in (a, b): card(i, 540, 184, 640, 118, '0b1c4a', .62, 34, 'bfe6ff', 4); label(i, GAME, 470, 160, 46, 'b', sw=6); label(i, 'by ' + OWNER, 470, 212, 29, 'w', sw=4, shade=1, fit=480); sixteen(i, 782, 184, .92)
    a, b = a[110:258, 210:870], b[110:258, 210:870]; return np.ascontiguousarray(np.concatenate([a, 255 - (b[..., :1] - a[..., :1])], 2)) # one sticker, worked out from how it looks on black and on white
def brand(img): return blit(img, _brand(), 540, 184) # small, at the top, all the way through
@functools.lru_cache(maxsize=1)
def _lens(): m = np.zeros((90, 90), np.uint8); cv2.circle(m, (38, 38), 24, 255, 9, cv2.LINE_AA); cv2.line(m, (56, 56), (78, 78), 255, 12, cv2.LINE_AA); a = m.astype(np.float32)[..., None] / 255; return stick(np.concatenate([rgb('5a6a8c') * a, a], 2))
def endcard(img, q, line): # q: seconds since it started. img is already dark
    k = back(q / .28, 2.2); label(img, GAME, 520, 420, 116, 'b', k, -.03 + .012 * sin(q * 5), sw=18, shade=12); label(img, 'ON ROBLOX', 520, 552, 58, 'w', back((q - .15) / .22))
    if q > .3: cap(img, q, line, 712, 58, t0=.3, gap=.06, x=520, maxw=840)
    if q > .5: # the name, typed into a search box
        z = back((q - .5) / .22, 1.6); size = 45; card(img, 520, 900, 830, 130, 'ffffff', 1., 64, '16224a', 10, z); blit(img, _lens(), 168, 902, z); n = OWNER[:int(clamp((q - .7) / .75) * len(OWNER))]; w = text_w(n, size)
        if n: blit(img, text(n, size, ('16224a', '16224a'), '16224a', 1), 226 + w / 2, 900)
        if int(q * 3) % 2 == 0: cv2.rectangle(img, (int(234 + w), 868), (int(239 + w), 932), (22, 34, 74), -1)
    if q > .9: z = lerp(2.4, 1, out((q - .9) / .16)); card(img, 520, 1095, 720, 124, 'e0203a', clamp((q - .9) / .1), 34, 'ffffff', 10, z); label(img, '16+ ONLY FOR NOW', 520, 1095, 50, 'w', z, sw=3, shade=2)
    return img
ENDINGS = ("SEARCH *THIS* NAME|TO FIND THE RIGHT ONE", "THERE ARE A LOT OF THESE.|*THIS* ONE IS MINE", "LOOK UP MY *NAME*|SO YOU GET THE REAL ONE", "WANT TO PLAY IT?|SEARCH *THIS* NAME", "THE ONE IN THE VIDEO|IS BY *THIS* PERSON")

class Short:
    idea, tunes, music, hooks = '', ('bounce',), .5, ('',)
    def __init__(s, seed, **pick): # pick: anything already decided: place, sky, tune, crew, hook
        s.seed, s.pick = int(seed), pick; s.r = np.random.default_rng([s.seed, zlib.crc32(s.idea.encode())]); s.place, s.sky = s.opt('place', MAPS), s.opt('sky', tuple(SKY)); s.style = s.opt('tune', s.tunes); s.crew = s.opt('crew', ('mix', *ICES)); s.hook = s.opt('hook', s.hooks); s.line = s.any(ENDINGS)
        s.tune = Tune(s.style, s.seed); s.title, s.dur, s.ev = '', 20., []; s.plan(); s.end = s.dur + END; s._dark, s._old = None, (None, None)
    def opt(s, k, all_): v = s.any(all_); return s.pick[k] if s.pick.get(k) in all_ else v # always draws a number, so the rest stays the same
    def any(s, l): return l[int(s.r.integers(len(l)))]
    def some(s, l, n): return [l[int(i)] for i in s.r.permutation(len(l))[:n]]
    def cast(s, n): # n different snowmen, from the chosen ice first
        a = s.some(ICES[s.crew]['skins'], min(n, 5)) if s.crew in ICES else []; return s.some(a + s.some([k for k in SKINS if k not in a], n - len(a)), n)
    def about(s): return dict(idea=s.idea, place=s.place, sky=s.sky, tune=s.style, crew=s.crew, hook=s.hook)
    def on(s, t, *sounds, v=.5, bus='fx', pan=0.): s.ev += [(t, bus, x, v, pan) for x in sounds] # something to hear at t
    def talk(s, t, words, pitch=330., v=.9, **k): s.on(t, say(re.sub('[^a-z ,.]', '', words.lower()), pitch, **k), v=v, bus='vo')
    def shoot(s, rw, cam, z=4, r=44, sd=None, **k): return shoot(rw, cam, sky_light(s.sky, sd), center=(0, 0, z), radius=r, fog=sky_fog(s.sky), **k)
    def key(s, t): return None # the same as for the picture before: nothing moved, no need to draw it again
    def frame(s, t):
        if t < s.dur:
            k = s.key(t)
            if k is None: return brand(s.over(s.draw(t), t))
            if k != s._old[0]: s._old = (k, s.draw(t))
            return brand(s.over(s._old[1].copy(), t))
        q = t - s.dur
        if s._dark is None: s._dark = s.draw(s.dur - .01)
        img = cv2.addWeighted(s._dark, 1 - .52 * ease(q / .25), np.full_like(s._dark, (10, 24, 66)), .52 * ease(q / .25), 0) if q < .25 else s._dark.copy()
        if q >= .25 and not getattr(s, '_done', 0): s._dark = cv2.addWeighted(s._dark, .48, np.full_like(s._dark, (10, 24, 66)), .52, 0); s._done = 1; img = s._dark.copy()
        return endcard(img, q, s.line)
    def over(s, img, t): return img
    def cuts(s): return () # when the music stops
    def sound(s, path):
        tr = Track(s.end); s.tune.add(tr, 0, s.end - .05); d = s.dur; s.on(d, whoosh(.3)); s.on(d + .1, ding('G5'), v=.4); s.on(d + .9, boom(1, 60, .7), v=.7)
        for i in range(20): s.on(d + .7 + i * .037, tick(1., i % 2 == 0), v=.16)
        for t, bus, x, v, pan in s.ev: tr.add(bus, t, x, v, pan)
        return tr.master(path, s.cuts(), mv=s.music)

# ---------------------------------------------------------------- things several ideas use
def sun_at(pos, scale, kind='grin', name='Sunny', t=0., tilt=0., **k): return move(sun(name, sun_face(kind, **k) if name in PLAIN_SUNS else None, t * .35, 1.25, 1 + .06 * sin(t * 5)), M(pos, A(tilt, 0, 0)), scale)
def disc(pos, r, c='ffd23f', emit=.75, h=.08): return B((h, 2 * r, 2 * r), pos, c, A(0, 0, pi / 2), type=2, emit=emit, bevel=.02)
def hook(img, t, s, t1, y=1450, size=84): return cap(img, t, s, y, size, t0=-1, t1=t1, x=510, maxw=820) # the first words, there from the first picture on
def tag(img, cam, p, s, c='14245a', scale=1., size=46): x, y, z = project(cam, p); card(img, x, y, max(76, text_w(s, size) + 44), 76, c, .92, 34, 'ffffff', 5, scale); return label(img, s, x, y, size, 'w', scale, sw=3, shade=2)

# ---------------------------------------------------------------- 1. the Sun melts them one by one, the last one wins
class Melt(Short):
    idea, tunes = 'melt', ('sneak', 'trap', 'chase', 'house', 'epic', 'silly')
    hooks = ('PICK A *NUMBER*|LAST ONE LEFT ~WINS', 'WHICH ONE|MELTS *LAST?*', 'CHOOSE ONE *NOW*|BEFORE IT ~STARTS', '9 SNOWMEN|~1 SUNBEAM', 'IF YOURS *WINS*|YOU HAVE TO COMMENT')
    def plan(s):
        s.who = s.cast(9); s.pos = [((1 - i % 3) * 5.3 + s.r.uniform(-.3, .3), 0, (i // 3) * 8.2 - 1) for i in range(9)]; order = s.some(range(9), 9); s.sun = s.any(PLAIN_SUNS[:5]); alive = list(range(9)); t = 2.7; s.path = [(t - .4, order[0])]; s.dead = {}
        for n, k in enumerate(order[:-1]): # the light jumps around, gets slower, stops on someone
            last2 = len(alive) == 2; steps = int(s.r.integers(3, 6)) + (2 if n == 0 else 0) + (5 if last2 else 0); at = s.path[-1][1]
            for j in range(steps):
                gap = (.10 if last2 else .085) + (.24 if last2 else .13) * (j / steps) ** 2; near = [a for a in alive if a != at] or alive; at = k if j == steps - 1 else s.any([a for a in near if a != k or j < steps - 2] or near); s.path.append((t, at)); s.on(t, tick(1., j % 2 == 0), v=.5); t += gap
            if s.r.random() < (.75 if last2 else .22) and len(alive) > 1: # it changes its mind
                o = s.any([a for a in alive if a != k]); s.path[-1] = (s.path[-1][0], o); t += .28; s.path.append((t, k)); s.on(t, tick(1.), v=.6)
            t += .30 if not last2 else .5; s.dead[k] = t; alive.remove(k); s.on(t, sizzle(.5), v=.6); s.on(t + .28, splash(), v=.6); s.talk(t - .22, s.any(('oh no', 'why me', 'nooo', 'help', 'not me')), float(s.r.uniform(300, 480)), .7); t += .52
        s.won, s.win = order[-1], t; s.dur = t + 2.3; s.on(t, crash(), brass('C4', .6), brass('E4', .6), brass('G4', .6), v=.45); s.on(t + .1, clap(), v=.4); s.talk(t + .35, 'yay i did it yes', 420)
        s.title = s.any(('Last snowman to melt wins', 'Pick a number before the Sun picks for you', 'Only 1 of 9 snowmen makes it', 'Which one did you pick?')); s.on(.1, whoosh(.4)); [s.on(.08 + i * .05, pop(420 * 2 ** (i / 12)), v=.3) for i in range(9)]
    def draw(s, t):
        k = back((t - s.win) / .5, .6) if t > s.win else 0; w = s.pos[s.won]; hit = max([0.] + [clamp(1 - (t - d) / .22) for d in s.dead.values() if t >= d]); s.cam = camera(lerp3((0, 21.5 - .3 * hit, -25.5 + .8 * hit), (w[0] * .6, 9, w[2] - 19), clamp(k)), lerp3((0, 1.6, 6.6), (w[0], 3.6, w[2]), clamp(k)), lerp(50, 44, clamp(k)))
        at = [p for a, p in s.path if a <= t]; at = at[-1] if at and t < s.win else None; o = [place(s.place)]; s.lit = at
        for i, (skin, p) in enumerate(zip(s.who, s.pos)):
            q = t - s.dead.get(i, 1e9); drop = 9 * (1 - out((t + .2 - i * .05) / .3))
            if q > .75: o.append(puddle(p, .9, hat=on_puddle(skin), t=t)); continue
            if q > 0: o.append(melting(skin, p, 0, q / .75, t, SCARED(m=.62), .9)); continue
            if i == s.won and t > s.win: o.append(man(skin, p, sin(t * 2) * .3, dance(t, s.tune.bpm, s.seed), HAPPY(abs(sin(t * 9))))); continue
            o.append(man(skin, p, 0, panic(t + i) if at == i else idle(slow(t) + i * .7), SCARED(blink=0) if at == i else calm((clamp((s.pos[at][0] - p[0]) * .2, -1, 1), .3)) if at is not None else calm((0, .6)), lift=drop))
        if at is not None: o.append(disc((s.pos[at][0], .05, s.pos[at][2]), 2.9))
        if t > s.win: o.append(confetti(s.seed, 90, t - s.win, (w[0] - 9, w[0] + 9, 0, 17, w[2] - 7, w[2] + 9)))
        o.append(sun_at((0, 7.4, 27), .25, 'grin', s.sun, slow(t), talk=.5 + .5 * sin(t * 11) if hit or t < .6 else 0, look=(0, -1), tilt=.35)); img = s.shoot(rows(*o), s.cam, 7, 27)
        return beam(img, s.cam, (0, 7.4, 23), (s.pos[at][0], 0, s.pos[at][2]), 2.9, .9) if at is not None else img
    def over(s, img, t):
        for i, p in enumerate(s.pos):
            q = t - s.dead.get(i, 1e9); a = back((t - .1 - i * .05) / .2)
            if q < 0 and a > 0 and t < s.win: tag(img, s.cam, (p[0], 1.6, p[2] - 2.4), str(i + 1), 'e0203a' if s.lit == i else '14245a', a * (1.18 if s.lit == i else 1))
        n = 9 - sum(d <= t for d in s.dead.values())
        if t < 2.5: hook(img, t, s.hook, 2.4, 1470)
        elif t < s.win: q = min([t - d for d in s.dead.values() if d <= t] + [9]); label(img, f'{n} LEFT', 540, 1450, 84, 'y' if n > 2 else 'r', 1 + .35 * clamp(1 - q / .2))
        else: cap(img, t, f'*NUMBER* *{s.won + 1}* WINS!|DID YOU PICK IT?', 370, 92, t0=s.win + .05)
        return flash(img, .5 * clamp(1 - (t - s.win) / .15)) if t >= s.win else img

# ---------------------------------------------------------------- 2. five snowmen run for the shade, the Sun is right behind them
def tree(x, z, c1, c2, k=1.): return rows(B((1.2 * k, 3 * k, 1.2 * k), (x, 1.5 * k, z), '6b3f22'), *[B((w * k, 2.2 * k, w * k), (x, (3.6 + i * 1.9) * k, z), c1 if i < 3 else c2) for i, w in enumerate((6.2, 4.6, 3.0, 1.6))])
def cane(x, z, k=1.): return rows(*[B((.7 * k, 1.1 * k, .7 * k), (x, (.55 + i * 1.1) * k, z), ('e0243a', 'ffffff')[i % 2]) for i in range(6)], B((2.0 * k, .7 * k, .7 * k), (x + .65 * k, 6.9 * k, z), 'e0243a'), B((.7 * k, 1.0 * k, .7 * k), (x + 1.3 * k, 6.2 * k, z), 'ffffff'))
def lamp(x, z, c, k=1.): return rows(B((.5 * k, 6 * k, .5 * k), (x, 3 * k, z), '26304e'), B((1.5 * k, 1.5 * k, 1.5 * k), (x, 6.6 * k, z), c, emit=1.2), B((1.9 * k, .4 * k, 1.9 * k), (x, 7.5 * k, z), '26304e'))
class Race(Short):
    idea, tunes = 'race', ('chase', 'chip', 'house', 'silly', 'trap')
    hooks = ('WHO GETS TO|THE *SHADE* FIRST?', 'PICK A RUNNER|BEFORE THEY *GO', '5 RUN. *1* MAKES IT', 'WHO WINS?|*COMMENT* BEFORE IT ENDS', 'THE SUN MELTS|WHOEVER IS ~LAST')
    LONG = 118.
    def plan(s):
        s.who = s.cast(5); s.cols = s.some(PARTY, 5); s.x = [(2 - i) * 3.15 for i in range(5)]; n = 24 * 40; s.t0 = 2.1; p = np.zeros((5, n)); v = np.full(5, 7.5); s.slip = [[] for _ in range(5)]; s.dead = {}; r = s.r; fav = r.uniform(.94, 1.06, 5); mark = [LG * s.LONG for LG in (.34, .62, .84)]; ph = r.uniform(0, 6, (5, 3))
        for f in range(1, n):
            t = f / 24; p[:, f] = p[:, f - 1]
            if t < s.t0: continue
            up = [i for i in range(5) if i not in s.dead]; lead = max(p[i, f] for i in up)
            for i in up:
                q = t - s.t0; want = 8.6 * fav[i] * (1 + .22 * sin(q * .9 + ph[i, 0]) + .14 * sin(q * 2.1 + ph[i, 1])) + .10 * (lead - p[i, f]); v[i] += (want - v[i]) * .10
                if s.slip[i] and t - s.slip[i][-1] < .75: v[i] = 2.6
                elif q > 1.2 and r.random() < .0045 and p[i, f] < s.LONG - 16: s.slip[i].append(t)
                p[i, f] += v[i] / 24
            if mark and lead > mark[0]: mark.pop(0); k = min(up, key=lambda i: p[i, f]); s.dead[k] = t; continue
            if lead >= s.LONG: s.won = max(up, key=lambda i: p[i, f]); s.win = t; k = min(up, key=lambda i: p[i, f]); s.dead[k] = t + .25; break
        s.p, s.dur = p, s.win + 2.2; s.set = []; c1, c2 = s.any((('1f9a5c', 'f4faff'), ('2aa7a0', 'f4faff'), ('e07ab8', 'fff0fa'), ('7a5cd6', 'e8e0ff'), ('d9822b', 'fff3dc')))
        for i in range(16):
            for sd in (-1, 1): z = i * 11 + r.uniform(-3, 3) - 12; x = sd * r.uniform(12.5, 17); s.set.append((z, s.any((tree(x, z, c1, c2, r.uniform(.8, 1.5)), cane(x * .9, z), lamp(x * .86, z, 'ffd76a'), tree(x, z, c1, c2, r.uniform(1, 1.7))))))
        s.snow = s.any(('f3f7ff', 'eaf4ff', 'fff4ea', 'f3ecff')); s.on(.05, whoosh(.4)); [s.on(s.t0 - .9 + i * .45, ding('E5' if i < 2 else 'E6', .8)) for i in range(3)]; s.talk(.5, s.any(('oh no here it comes', 'run run run', 'who wants a hug')), 120, rate=.8, size=1.35)
        for i in range(5): st = s.dead.get(i, s.win); a = s.t0; [s.on(a + j / 3.1, boing(170 + 25 * i, .5), v=.13, pan=(i - 2) * .3) for j in range(int((st - a) * 3.1))]; [s.on(x, boing(420, 1., .3), zap(.5, .25), v=.25) for x in s.slip[i]]
        for i, t in s.dead.items(): s.on(t, sizzle(.6), v=.6); s.on(t + .3, splash(), v=.6); s.talk(t - .1, 'nooo', 420, .8); s.on(t + .25, laugh(110, 1., 3), v=.8, bus='vo')
        s.on(s.win, crash(), brass('C4', .7), brass('E4', .7), brass('G4', .7), v=.45); s.on(s.win + .2, clap(), v=.4); s.title = s.any(('Race to the shade', 'Last one to the shade melts', '5 snowmen, 1 Sun, 1 winner', 'Pick your runner'))
    def at(s, i, t): f = min(max(t, 0) * 24, s.p.shape[1] - 2); a = int(f); return lerp(s.p[i, a], s.p[i, a + 1], f - a) if a + 1 <= int(s.win * 24) else s.p[i, int(s.win * 24)] + (0 if i != s.won else 3.2 * out((t - s.win) / .6))
    def draw(s, t):
        z = [s.LONG - s.at(i, min(t, s.dead.get(i, 1e9))) for i in range(5)]; up = [i for i in range(5) if s.dead.get(i, 1e9) > t]; lead = min(z[i] for i in up); k = ease((t - s.win) / .7); foc = lead - 0 if t < s.win else lerp(s._foc, z[s.won], k)
        if t < s.win: s._foc = lead
        sx, sy = shake(t, .12) if t > s.t0 and t < s.win else (0, 0); s.cam = camera((sx + s.x[s.won] * .5 * k, 12.5 - 4 * k + sy, foc - 25 + 6 * k), (s.x[s.won] * k, 2.6, foc + 7 - 7 * k), 54); bump = clamp((t - s.t0) / 1.5)
        o = [B((46, 1, 260), (0, -.5, foc + 90), s.snow, mat=3, bevel=.1), *[B((17.4, .08, 1.5), (0, .03, round((foc - 20) / 7) * 7 + j * 7), 'cfe2fb') for j in range(12)], *[B((.22, .1, 260), ((j - 2.5) * 3.15, .05, foc + 90), 'b4cff2') for j in range(6)], *[q for a, q in s.set if foc - 30 < a < foc + 80]]
        o += [*[B((w, h, d), (x, 21 + y, 10 + z_), 'f7fbff') for w, h, d, x, y, z_ in ((22, 4, 13, 0, 0, 0), (12, 4, 9, -3, 3, 0), (8, 3, 8, 6, 2.6, 1), (28, 2.4, 8, 0, -.6, 1))], *[B((1, 15.4, 1), (a, 7.7, 4.8), 'e0243a') for a in (-13, 13)], *[B((2.4, 2.2, .6), ((j - 5) * 2.4, 16.2, 4.8), ('16224a', 'ffffff')[j % 2]) for j in range(11)], *[B((2.2, .06, 1.1), ((j - 3.5) * 2.2, .09, 4.2 + e * 1.1), ('16224a', 'ffffff')[(j + e) % 2]) for j in range(8) for e in (0, 1)]] # a cloud, the gate and the line
        for i in range(5):
            p = (s.x[i], 0, z[i]); q = t - s.dead.get(i, 1e9)
            if q > .7: o.append(puddle(p, .7, hat=on_puddle(s.who[i]), t=t)); continue
            if q > 0: o.append(melting(s.who[i], p, 0, q / .7, t, SCARED(m=.62), .7)); continue
            sl = [t - a for a in s.slip[i] if 0 <= t - a < .75]; last = len(up) > 1 and z[i] == max(z[j] for j in up)
            if t < s.t0: act, face, lean = idle(t + i, 1.3), calm((0, .2)), None
            elif i == s.won and t > s.win + .5: act, face, lean = cheer(t), HAPPY(abs(sin(t * 9))), None
            elif sl: act, face, lean = panic(t), SCARED(m=.55), A(0, 0, .5 * sin(sl[0] / .75 * 2 * pi) * (1 - sl[0] / .75))
            else: act, face, lean = hop(t + i * .13, 3.1, 1.15), SCARED(m=.6) if last else calm((0, 0), .5), A(-.12, 0, 0)
            o.append(man(s.who[i], p, 0, act, face, scale=.8, lean=lean))
        back_ = max(z[i] for i in up) if t < s.win else z[s.won] + 14; s._sz = back_ if not hasattr(s, '_sz') or t < .1 else s._sz + (back_ - s._sz) * .09; sz = s._sz + 14; near = max([0.] + [clamp(1 - abs(t - d) / .4) for d in s.dead.values()]); o.append(sun_at((sx, 8.6 + .5 * sin(t * 3), sz), .34, 'grin', 'Sunny', t, talk=.6 * near + .3 * abs(sin(t * 6)), look=(0, -.8), tilt=.12))
        if t > s.win: o.append(confetti(s.seed, 90, t - s.win, (-9, 9, 0, 15, z[s.won] - 6, z[s.won] + 8)))
        img = s.shoot(rows(*o), s.cam, foc + 8, 30, sd=(-.35, .78, .42)); s._z = z
        for i, d in s.dead.items():
            if -.45 < t - d < .5: img = beam(img, s.cam, (sx, 8.6, sz - 6), (s.x[i], 0, z[i]), 2.1, 1 - clamp((t - d) / .5))
        return img
    def over(s, img, t):
        up = [i for i in range(5) if s.dead.get(i, 1e9) > t]
        if t < s.win + .3:
            for i in up: tag(img, s.cam, (s.x[i], 6.6 + (1. * abs(sin(t * 3.1 * pi)) if t > s.t0 else 0), s._z[i]), str(i + 1), s.cols[i], back((t - .1 - i * .06) / .2), 40)
        if t < s.t0 - .2: hook(img, t, s.hook, s.t0 - .3)
        elif t < s.t0 + .6: label(img, 'GO!', 540, 420, 170, 'g', back((t - s.t0) / .18, 2.5) * (1 - seg(t, s.t0 + .5, s.t0 + .6)), -.06)
        elif t < s.win: # who is where
            want = sorted(range(5), key=lambda i: (s.dead.get(i, 1e9) <= t, s._z[i])); s._y = getattr(s, '_y', {i: 330. + 62 * i for i in range(5)})
            for n, i in enumerate(want): s._y[i] += (330 + 62 * n - s._y[i]) * .3; gone = i not in up; card(img, 160, s._y[i], 200, 54, '5a6a8c' if gone else s.cols[i], .55 if gone else .95, 20, 'ffffff', 3); label(img, f'{i + 1}', 84, s._y[i], 34, 'w', sw=3, shade=1); label(img, 'MELTED' if gone else f'{n + 1}' + ('ST', 'ND', 'RD', 'TH', 'TH')[n], 178, s._y[i], 27, 'w', sw=3, shade=1, alpha=.7 if gone else 1)
        else: cap(img, t, f'*NUMBER* *{s.won + 1}* WINS!|DID YOU PICK IT?', 372, 92, t0=s.win + .25)
        return speed(img, t, .30) if s.win > t > s.win - 2.2 else flash(img, .5 * clamp(1 - (t - s.win) / .15)) if t >= s.win else img

# ---------------------------------------------------------------- 3. which skin is it? Four rounds, each harder
def answers(img, t, names, right, t0, t1, y=1235): # three answers, the right one lights up at t1
    for i, n in enumerate(names):
        a = back((t - t0 - i * .07) / .2, 1.5); won = t >= t1 and i == right; lost = t >= t1 and not won
        if a > 0: yy = y + i * 118; card(img, 500, yy, 760, 100, '2fae4e' if won else '14245a', .95 if not lost else .55, 34, 'ffffff', 6, a * (1 + (.08 * clamp(1 - (t - t1) / .25) if won else 0))); label(img, 'ABC'[i], 180, yy, 54, 'y', a, sw=5, alpha=.4 if lost else 1); label(img, n, 535, yy, 50, 'w', a, sw=5, fit=540, alpha=.4 if lost else 1)
    return img
class Guess(Short):
    idea, tunes = 'guess', ('trap', 'house', 'sneak', 'lofi', 'bounce')
    hooks = ('GUESS THE *SKIN*|THE LAST ONE IS ~HARD', 'HOW MANY CAN|YOU *GUESS?*', '4 ROUNDS|DO YOU KNOW THEM *ALL?*', 'CAN YOU GET|*4* OUT OF *4?*')
    def plan(s):
        s.rounds, t = [], 0.; who = s.cast(4); ways = ['shadow', 'close', 'back', 'pixel']; s.some(ways, 1); ways = [ways[i] for i in s.r.permutation(4)]
        for i, (k, w) in enumerate(zip(who, ways)):
            same = [x for x in (ICES[SKINS[k]['ice']]['skins'] if SKINS[k]['ice'] else STARS) if x != k and i >= 2]; no = (s.some(same, 2) + s.some([x for x in SKINS if x != k and x not in same], 2))[:2]; three = s.some([k, *no], 3); q = 3.6 if i else 4.2; s.rounds.append((t, t + q, t + q + 1.35, k, w, three, s.any(('58c4ff 3aa0ee', 'ff8fb8 f06a9c', 'ffc94d f7a823', '8be36b 62c544', 'b98cff 9562ee', '5fe0cf 35bfae')).split()))
            s.on(t, whoosh(.3)); s.on(t + .12, pop(500)); [s.on(a, tick(1., j % 2 == 0), v=.35 + .1 * j) for j, a in enumerate(np.arange(t + q - 2.0, t + q - .05, .4))]; s.on(t + q, bell(), clap(), v=.5); s.on(t + q + .05, coin(1, i), v=.5); s.talk(t + q + .1, s.any(('hey it is me', 'yes you got me', 'hello hello', 'ta da')), float(s.r.uniform(280, 460))); t += q + 1.35
        s.dur = t + 1.2; s.on(t, crash(.6), v=.4); s.title = s.any(('Guess the skin', 'Can you get 4 out of 4?', 'How well do you know the skins?', 'Guess all 4 skins'))
    def now(s, t): return next(((i, r) for i, r in enumerate(s.rounds) if t < r[2]), (3, s.rounds[3]))
    def draw(s, t):
        i, (t0, t1, t2, k, w, three, c) = s.now(t); q, open_ = t - t0, t >= t1; o = [studio(c[0], c[1], mixc(c[0], 'ffffff', .55), y=6.5)]; top = who(k).top; mid = top / 2; cam = camera((0, 6.2, -19.5), (0, .9, 0), 47)
        if open_: m = man(k, (0, 0, 0), .5 * sin((t - t1) * 3), dance(t, s.tune.bpm, i + s.seed), None, scale=1.25 * back((t - t1) / .3, 1.6))
        elif w == 'shadow': m = paint(man(k, (0, 0, 0), .5 * sin(q * 1.3), idle(t), scale=1.25), '101a3c', 1.)
        elif w == 'back': m = man(k, (0, 0, 0), pi + .35 * sin(q * 1.3), idle(t), scale=1.25)
        else: m = man(k, (0, 0, 0), .4 * sin(q * 1.3), idle(t), scale=1.25)
        if w == 'close' and not open_: u = ease(q / (t1 - t0)); side = 1 if (s.seed + i) % 2 else -1; cam = camera((side * 1.2, lerp(top * 1.15, mid * 1.3, u), -5.4 - 2.6 * u), (side * lerp(.9, .3, u), lerp(top * .98, mid * 1.3, u), 0), 40)
        img = shoot(rows(*o, m, confetti(i, 60, t - t1, (-8, 8, 0, 14, -4, 5)) if open_ else None), cam, studio_light(), center=(0, 4, 0), radius=22, fog=((1, 1, 1), 0, 0), dark=.30)
        if w == 'pixel' and not open_: n = int(lerp(11, 21, ease(q / (t1 - t0)))); y0, y1 = 246, 1170; a = cv2.resize(cv2.resize(img[y0:y1], (n, max(1, int(n * (y1 - y0) / W))), interpolation=cv2.INTER_AREA), (W, y1 - y0), interpolation=cv2.INTER_NEAREST); img[y0:y1] = a
        return flash(img, .7 * clamp(1 - (t - t1) / .16)) if open_ else img
    def over(s, img, t):
        i, (t0, t1, t2, k, w, three, c) = s.now(t)
        if t >= s.rounds[3][2]: return cap(img, t, 'HOW MANY DID|YOU *GET?*', 1330, 100, t0=s.rounds[3][2], x=510)
        if i == 0 and t < 1.5: return hook(img, t, s.hook, 1.4, 1330, 90)
        answers(img, t, [nm(x) for x in three], three.index(k), t0 + (1.5 if i == 0 else .1), t1); lvl = (('EASY', 'g'), ('MEDIUM', 'y'), ('HARD', 'r'), ('IMPOSSIBLE', 'p'))[i]; label(img, lvl[0], 540, 312, 74, lvl[1], back((t - t0) / .2), sw=10)
        if t < t1: timebar(img, 1 - (t - t0) / (t1 - t0), 1122, 640)
        else: label(img, SKINS[k]['rarity'].upper(), 540, 1110, 52, 'y', back((t - t1 - .1) / .2))
        return img

# ---------------------------------------------------------------- 4. one of them is different
@functools.lru_cache(maxsize=None)
def covered(k): # glasses, a beard or a mask in front of the eyes or the smile
    h = who(k).parts['h']; e = _ext(h); return any(((np.abs(h[:, 15]) - e[:, 0] < x) & (h[:, 16] - e[:, 1] < b) & (h[:, 16] + e[:, 1] > a) & (h[:, 17] - e[:, 2] < -1.17)).any() for x, a, b in ((.8, 1.05, 1.68), (.4, .62, .80)))
class Odd(Short):
    idea, tunes = 'odd', ('sneak', 'lofi', 'bounce', 'trap', 'silly')
    hooks = ('ONE OF THEM|IS *DIFFERENT*', 'FIND THE *ODD* ONE|YOU HAVE ~5~ ~SECONDS', 'SOMETHING IS ~WRONG|WITH *ONE* OF THEM', 'CAN YOU SEE|WHICH ONE IS *NOT* LIKE THE REST?')
    def plan(s):
        plain = [k for k in SKINS if who(k).plain and not covered(k)]; s.rounds, t = [], 0.; own = [x for x in plain if SKINS[x]['ice'] == s.crew]; three = (s.some(own, 3) + s.some([x for x in plain if x not in own], 3))[:3]; hows = s.some(('smile', 'nose', 'wink', 'look', 'cheeks', 'brow'), 3)
        for i in range(3):
            k = three[i]; q = (5.6, 5., 5.)[i]; n = (4, 5, 5)[i]; m = (3, 4, 4)[i]; s.rounds.append((t, t + q, t + q + 1.7, k, hows[i], n, m, int(s.r.integers(n)), int(s.r.integers(m)), s.any(('8a5a34', '3f6fb5', 'b5486a', '3f9a6d', '6a4fb0'))))
            s.on(t, whoosh(.3)); [s.on(a, tick(1., j % 2 == 0), v=.3 + .06 * j) for j, a in enumerate(np.arange(t + q - 2.5, t + q - .05, .5))]; s.on(t + q, bell(), v=.6); s.on(t + q + .05, whoosh(.25), v=.5); s.talk(t + q + .3, s.any(('oh you found me', 'hehe it was me', 'oops', 'hi')), float(s.r.uniform(300, 470))); t += q + 1.7
        s.dur = t + 1.0; s.title = s.any(('Find the odd one out', 'Only one of them is different', 'You have 5 seconds', 'Can you spot the difference?')); s.on(t, crash(.5), v=.4)
    def now(s, t): return next(((i, r) for i, r in enumerate(s.rounds) if t < r[2]), (2, s.rounds[2]))
    def draw(s, t):
        i, (t0, t1, t2, k, how, n, m, a, b, wood) = s.now(t); q = t - t0; gx, gy = 4.7, 8.; w, h = n * gx, m * gy; vh = max((h + .5) / .565, (w + 1.4) / .515); z = ease((t - t1) / .4) * (1 - ease((t - t2 + .3) / .3) * (i < 2)); px, py = ((n - 1) / 2 - a) * gx, (m - 1 - b) * gy; dist = vh / (2 * tan(.18)) + 2.4; mid = h / 2 - .046 * vh
        cam = camera((px * .9 * z, lerp(mid + 2, py + 4, z), -lerp(dist, dist * .45, z)), (px * z, lerp(mid, py + 2.6, z), 0), .36 * 180 / pi); t8 = slow(t); blink = 1 if (t8 + .4) % 2.7 < .12 else 0; dark = mixc(wood, '000000', .35)
        usual, odd = dict(smile=(calm(blink=blink), rows(eyes(pupil=.36, y=1.38, lid=blink), carrot(), dots(((-.40, -.14), (-.21, .02), (0, .08), (.21, .02), (.40, -.14)), .78), cheeks())), nose=(calm(blink=blink), rows(eyes(pupil=.36, y=1.38, lid=blink), smile(), cheeks())), wink=(calm(blink=blink), rows(eyes(pupil=.36, y=1.38, wink=True), carrot(), smile(), cheeks())), look=(calm((.7, 0), blink=blink), calm((-.7, 0), blink=blink)), cheeks=(calm(blink=blink), rows(eyes(pupil=.36, y=1.38, lid=blink), carrot(), smile())), brow=(calm(blink=blink), rows(eyes(pupil=.36, y=1.38, lid=blink, brow=(.12, .35)), carrot(), smile(), cheeks())))[how]
        o = [B((w + 30, h + 60, 1), (0, h / 2, 4.6), dark, mat=2), *[B((w + 1.4, .5, 6.4), (0, j * gy - .25, .8), wood, mat=2) for j in range(m + 1)], *[B((.6, h + .5, 6.4), (e * (w / 2 + .6), h / 2, .8), wood, mat=2) for e in (-1, 1)]]; bob = idle(t8, .8)
        for x in range(n):
            for y in range(m): me = (x, y) == (a, b); o.append(man(k, (((n - 1) / 2 - x) * gx, (m - 1 - y) * gy, .4), 0, cheer(t, .4) if me and t > t1 + .4 else bob, odd if me else usual, scale=.97))
        s._ring = project(cam, (px, py + 3.4, -1)); return shoot(rows(*o), cam, light((-.32, .55, -.78), (2.5, 2.3, 2.0), .06, (.55, .60, .80), (.70, .72, .84), (.60, .56, .60)), center=(0, h / 2, 0), radius=max(w, h) * .62, fog=((1, 1, 1), 0, 0), dark=.25)
    def over(s, img, t):
        i, (t0, t1, t2, *_, ) = s.now(t)
        if t >= s.rounds[2][2]: return cap(img, t, 'DID YOU GET|*ALL* *3?*', 1440, 104, t0=s.rounds[2][2], x=510)
        if t1 <= t: ring(img, s._ring[0], s._ring[1], 210 + 150 * ease((t - t1) / .4), (t - t1) / .3); label(img, 'HERE!', 510, 1400, 110, 'y', back((t - t1 - .1) / .2)); return flash(img, .5 * clamp(1 - (t - t1) / .15))
        if i == 0 and t < 1.9: hook(img, t, s.hook, 1.8, 1480, 80)
        else: label(img, ('LEVEL 1', 'LEVEL 2', 'LEVEL 3')[i], 540, 300, 64, ('g', 'y', 'r')[i], back((t - t0 - (1.9 if i == 0 else 0)) / .2), sw=10); timebar(img, 1 - (t - t0) / (t1 - t0), 1475, 700)
        return img

# ---------------------------------------------------------------- 5. follow the crystal under the hats
class Cups(Short):
    idea, tunes = 'cups', ('sneak', 'silly', 'bounce', 'chase', 'chip')
    hooks = ('FOLLOW THE|*CRYSTAL*', 'KEEP YOUR EYES|ON THE *CRYSTAL*', 'WHERE DOES THE|*CRYSTAL* GO?', 'IT GETS ~FASTER|EACH TIME')
    X = (3.9, 0., -3.9)
    def plan(s):
        s.host = s.any([k for k in SKINS if who(k).plain and not covered(k)]); s.rounds, t = [], 0.; slot = [0, 1, 2]; c = s.any(('e0243a', '2f7fe0', '8a3fd0', 'f0a020', '1fa06a')); s.hat = rows(B((3.7, .42, 3.7), (0, .21, 0), '22222e', bevel=.12), B((2.5, 2.9, 2.5), (0, 1.8, 0), '22222e', bevel=.12), B((2.6, .75, 2.6), (0, .8, 0), c, bevel=.06), B((2.2, .3, 2.2), (0, 3.35, 0), SNOW, bevel=.14))
        for i, (n, d) in enumerate(((4, .48), (7, .31), (10, .225))):
            h = int(s.r.integers(3)); show = 1.7 if i == 0 else 1.0; a = t + show; moves = []; last = None; now = list(slot)
            for j in range(n):
                p = s.any([q for q in ((0, 1), (1, 2), (0, 2)) if q != last]); last = p; moves.append((a, d * (1.18 if p == (0, 2) else 1), p, s.any((-1, 1)))); s.on(a, whoosh(d * .9, k=j % 3), v=.35, pan=s.r.uniform(-.4, .4)); a += moves[-1][1]
            ask = a + .15; back_ = ask + 2.3; end = back_ + 1.15; s.rounds.append((t, t + show - .25, ask, back_, end, h, now, moves)); s.on(t + show - .12, land(), boom(.5, 80, .3), v=.6); s.on(ask, bell(.7), v=.4); [s.on(ask + .3 + k * .4, tick(1., k % 2 == 0), v=.4) for k in range(5)]; s.on(back_, riser(.2), v=.2); s.on(back_ + .1, ding('E6'), coin(1, i), v=.6)
            s.talk(ask + .1, s.any(('where is it', 'hmm which one', 'do you know')), 300); s.talk(back_ + .25, s.any(('oh wow', 'you saw that', 'no way')), 340); slot = [slot[k] for k in range(3)]; t = end
            for _, _, (p, q), _ in moves: x, y = slot.index(p), slot.index(q); slot[x], slot[y] = q, p
        s.dur = t + 1.; s.on(t, crash(.5), v=.4); s.title = s.any(('Follow the crystal', 'Did you lose it?', 'It gets faster every round', 'Which hat is it under?'))
    def now(s, t): return next(((i, r) for i, r in enumerate(s.rounds) if t < r[4]), (2, s.rounds[2]))
    def draw(s, t):
        i, (t0, down, ask, up, end, h, slot, moves) = s.now(t); slot = list(slot); pos = {}
        for a, d, (p, q), way in moves:
            x, y = slot.index(p), slot.index(q)
            if a <= t < a + d: u = ease((t - a) / d); arc = 2.5 * sin(pi * u); pos[x] = (lerp(s.X[p], s.X[q], u), arc * way); pos[y] = (lerp(s.X[q], s.X[p], u), -arc * way)
            if t >= a + d: slot[x], slot[y] = q, p
        s.xs = [pos.get(k, (s.X[slot[k]], 0)) for k in range(3)]; o = [place(s.place)]; lifted = 1 - inn((t - down) / .22) if t < up else back((t - up) / .3, 1.4)
        if t < t0 + .25 and i: lifted = 1.
        for k in range(3):
            x, z = s.xs[k]; y = 5.2 * lifted if (k == h or t < up) and (k == h or t >= t0) else 5.2 * lifted * clamp((t - up - .25) * 4); y = 5.2 * lifted if t < up else (5.2 * lifted if k == h else 5.2 * back((t - up - .35) / .3, 1.4)); o.append(move(s.hat, M((x, y, z), A(0, .3 * sin(k + 1), .10 * sin(t * 9) * (y > .5) * (t < up)))))
        x, z = s.xs[h]
        if lifted > .02: o.append(move(CRY, M((x, 1.35 + .2 * sin(t * 4) * lifted, z), A(0, t * 1.6, 0)), .82))
        if t >= up: o.append(bits(i, 26, t - up, (x, 1.6, z), 7, 9, cols=('8fe9ff', 'ffffff', 'ffe27a'), emit=.7))
        face = SMUG() if ask <= t < up else HAPPY(abs(sin(t * 9))) if t >= up else calm((0, -.7)); act = dance(t, s.tune.bpm, s.seed) if t >= up else idle(t * 2.2 if t > down else t); o.append(man(s.host, (0, 0, 7.4), 0, act, face, scale=1.12))
        s.cam = camera((0, 12.6, -24), (0, 2.2, 1.6), 46); return s.shoot(rows(*o), s.cam, 2, 17)
    def over(s, img, t):
        i, (t0, down, ask, up, end, h, slot, moves) = s.now(t)
        if t >= s.rounds[2][4]: return cap(img, t, 'DID YOU KEEP|*UP?*', 1440, 110, t0=s.rounds[2][4], x=510)
        if i == 0 and t < 1.6: hook(img, t, s.hook, 1.5, 1440, 92)
        elif t < ask: label(img, ('ROUND 1', 'FASTER', 'FASTEST')[i], 540, 320, 84, ('g', 'y', 'r')[i], back((t - t0 - (1.6 if i == 0 else 0)) / .2))
        else:
            if t < up: cap(img, t, 'WHERE IS IT?', 330, 100, 'y', t0=ask); timebar(img, 1 - (t - ask) / (up - ask), 1440, 640)
            for k in range(3): x, z = s.xs[k]; n = s.X.index(x) if x in s.X else 0; ok = t >= up and k == h; tag(img, s.cam, (x, .2, z - 3.0), str(n + 1), '2fae4e' if ok else '14245a', back((t - ask) / .2) * (1.25 if ok else 1), 54)
        return flash(img, .35 * clamp(1 - (t - up) / .15)) if t >= up else img

# ---------------------------------------------------------------- 6. pause the video to get yours
FATES = (('YOU WIN THE ROUND', 'cheer', 'happy'), ('YOU MELT FIRST', 'melt', 'scared'), ('YOUR BEST FRIEND|PUSHES YOU OUT', 'fall', 'scared'), ('YOU FALL ASLEEP|IN THE SUN', 'nap', 'dead'), ('YOU SAVE|THE WHOLE TEAM', 'cheer', 'cool'), ('YOU SLIP AT|THE LAST SECOND', 'fall', 'dead'), ('YOU BECOME|THE SUN', 'sun', 'happy'), ('YOU HIDE|THE WHOLE TIME', 'hide', 'calm'), ('YOU DANCE INSTEAD|OF HIDING', 'dance', 'happy'), ('YOU TRUST THE|WRONG SNOWMAN', 'sad', 'sad'), ('YOU BETRAY|EVERYONE', 'idle', 'smug'), ('YOU CARRY EVERY|CRYSTAL ALONE', 'carry', 'mad'), ('YOU TURN INTO|A PUDDLE. TWICE', 'puddle', 'sad'), ('YOU FORGET|TO MOVE', 'idle', 'calm'))
class Pause(Short):
    idea, tunes = 'pause', ('trap', 'house', 'chase', 'chip', 'silly')
    hooks = ('PAUSE TO GET|YOUR *SNOWMAN*', 'TAP TO *PAUSE*|NO CHEATING', 'PAUSE IT|SEE WHO *YOU* ARE', 'PAUSE *3* TIMES|AND SAY WHAT YOU GOT')
    def plan(s):
        s.parts = [(0., 5.6, s.some([*SKINS], len(SKINS)), 'YOUR SNOWMAN'), (5.6, 10.6, s.some([*SUNS], len(SUNS)), 'YOUR SUN'), (10.6, 16.4, s.some(FATES, len(FATES)), 'WHAT HAPPENS TO YOU')]; s.dur = 17.6; s.c = s.some(('58c4ff 3aa0ee', 'ff8fb8 f06a9c', 'ffc94d f7a823', '8be36b 62c544', 'b98cff 9562ee', '5fe0cf 35bfae'), 3); s.me = s.any([k for k in SKINS if who(k).plain and not covered(k)])
        for a, b, *_ in s.parts: s.on(a, whoosh(.3), crash(.4), v=.5); [s.on(q, pop(500 + 260 * ((q * 7) % 1)), v=.16) for q in np.arange(a + .1, b, .2)]
        for a, w in ((.2, 'pause it now'), (3., 'come on do it'), (5.9, 'and again'), (10.9, 'last one')): s.talk(a, w, 340)
        s.title = s.any(('Pause to get your snowman', 'Pause it and comment what you got', 'What did you get?', 'Pause 3 times'))
    def now(s, t): return next(((i, p) for i, p in enumerate(s.parts) if t < p[1]), (2, s.parts[2]))
    def pick_(s, t): i, (a, b, l, _) = s.now(t); k = int((min(t, b - .02) - a) * 30 / (2, 3, 4)[i]); return i, k, l[k % len(l)]
    def draw(s, t):
        i, k, x = s.pick_(t); q = (k * .37) % 6; c = s.c[i].split(); room = studio(c[0], c[1], mixc(c[0], 'ffffff', .55), y=6.); cam = camera((0, 6.2, -20.5), (0, 3.0, 0), 47); lig = studio_light()
        if i == 0: o = man(x, (0, 0, 0), .35 * sin(q * 2), dance(q, 120, k), None, scale=1.42)
        elif i == 1: o = sun_at((0, 6.4, 2), .25, 'grin', x, q)
        else:
            _, act, face = x; f = dict(happy=HAPPY(1.), scared=SCARED(m=.6), dead=DEAD(), cool=COOL(), calm=calm((.7, 0)), sad=SAD(), smug=SMUG(), mad=MAD(talk=.5))[face]; k_ = dict(scale=1.42); me = s.me
            o = dict(cheer=lambda: rows(man(me, act=cheer(q), face=f, **k_), confetti(k, 50, 1., (-8, 8, 0, 14, -4, 5))), melt=lambda: melting(me, (0, 0, 0), 0, .55, q, f), fall=lambda: man(me, (0, .8, 0), 0, panic(q), f, lean=A(0, 0, 1.1), **k_), nap=lambda: man(me, act=idle(q), face=f, lean=A(.18, 0, .22), **k_), sun=lambda: rows(sun_at((0, 6.2, 2.5), .24, 'smile', t=q, open_=1.), move(hat_of('Classic'), M((0, 10.3, 1.5), A(0, 0, .15)), 1.7)), hide=lambda: rows(man(me, act=idle(q), face=f, **k_), B((4.6, 6.2, 1), (1.4, 3.1, -3.2), 'b9e6ff', gloss=.8), B((5., .5, 1.4), (1.4, 6.3, -3.2), 'f4faff')), dance=lambda: man(me, act=dance(q, 124, k), face=f, **k_), sad=lambda: man(me, act=idle(q), face=f, lean=A(.12, 0, 0), **k_), idle=lambda: man(me, act=idle(q), face=f, **k_), carry=lambda: man(me, act=idle(q), face=f, pose=HOLD, carry=rows(*[move(CRY, M((.25 * sin(j * 2), .4 + j * 2.0, -2.0)), .75) for j in range(3)]), **k_), puddle=lambda: rows(puddle((0, 0, -1), 1.15, water_eyes(), hat_of('Classic'), q)))[act]()
        return shoot(rows(room, o), cam, lig, center=(0, 4, 0), radius=22, fog=((1, 1, 1), 0, 0), dark=.30)
    def key(s, t): return s.pick_(t)[:2]
    def over(s, img, t):
        i, k, x = s.pick_(t); a, b, _, name = s.now(t)[1]
        if t >= s.parts[2][1]: return cap(img, t, 'SAY WHAT|YOU *GOT*', 1440, 112, t0=s.parts[2][1], x=510)
        hook(img, t, s.hook, 1.7, 366, 84) if t < 1.75 else label(img, name, 540, 320, 80, 'w', back((t - max(a, 1.75)) / .2), fit=900)
        if i == 0: label(img, nm(x), 510, 1300, 92, 'y', fit=800); label(img, SKINS[x]['rarity'].upper(), 510, 1400, 56, 'w')
        elif i == 1: label(img, SUNS[x]['name'].upper(), 510, 1330, 92, 'y', fit=800)
        else: cap(img, 1, x[0], 1320, 82, 'y', t0=-9, x=510, maxw=820)
        return img

# ---------------------------------------------------------------- 7. cracking the same ice until the rarest one comes out. These are the game's real odds
class Roll(Short):
    idea, tunes = 'roll', ('trap', 'house', 'epic', 'chip', 'lofi')
    hooks = ('CRACKING ICE UNTIL|I GET THE *RAREST*', 'I AM NOT STOPPING|UNTIL I GET *THIS*', 'HOW MANY TRIES|FOR A *4%* SKIN?', 'IT IS ONLY *4%*|HOW HARD CAN IT BE')
    def plan(s):
        s.ice = s.crew if s.crew in ICES else s.any([*ICES]); I = ICES[s.ice]; ks = I['skins']; s.best = min(ks, key=lambda k: SKINS[k]['odds']); od = np.array([SKINS[k]['odds'] for k in ks], float)
        while True:
            got = [ks[int(s.r.choice(len(ks), p=od / od.sum()))]]
            while got[-1] != s.best: got.append(ks[int(s.r.choice(len(ks), p=od / od.sum()))])
            if 5 <= len(got) <= 60: break
        s.got = got; n = len(got); have, s.spent, tot = set(), [], 0
        for k in got: tot += I['price'] - (I['price'] // 2 if k in have else 0); have.add(k); s.spent.append(tot) # a skin you already have gives half back
        t = 2.0; s.at = [] # (starts, opens, over)
        for i in range(n): slow_ = i < 2; last = i == n - 1; d1, d2 = (.75, .95) if slow_ else (2.2, 2.6) if last else (.10, max(.10, min(.34, 7.5 / n - .10))); s.at.append((t, t + d1, t + d1 + d2)); t += d1 + d2
        for i, (a, b, c) in enumerate(s.at):
            last = i == n - 1; big = i < 2 or last
            if big: [s.on(a + j * .12, tick(.8, j % 2 == 0), v=.3) for j in range(int((b - a) / .12))]
            if last: s.on(a, riser(b - a), v=.7); s.on(b, boom(1.), crash(), brass('C4', .8), brass('E4', .8), brass('G4', .8), v=.5); s.talk(b + .3, 'yes yes finally', 420)
            s.on(b, crack(), v=.6 if big else .28); s.on(b + .02, pop(420 + 30 * (i % 9)), v=.4)
        s.talk(s.at[0][2] - .5, 'nope', 300); s.talk(s.at[1][2] - .5, 'not again', 300); s.dur = t; s.title = s.any((f"Cracking {I['name']} until I get {SKINS[s.best]['name']}", f"{n} tries for a 4% skin", f"How many tries does {SKINS[s.best]['name']} take?")); s.on(0, whoosh(.3)); s.model = model('ICE ' + s.ice)
    def now(s, t): return next((i for i, a in enumerate(s.at) if t < a[2]), len(s.at) - 1)
    def cuts(s): a, b, _ = s.at[-1]; return ((a + .5, b),)
    def draw(s, t):
        i = s.now(t); a, b, c = s.at[i]; last = i == len(s.at) - 1; c1, c2, fl = pal(s.ice); o = [studio(c1, c2, fl, t * .5 if last and t > b else 0, y=6.)]; k = s.got[i]; z = 0.
        if t < s.at[0][0]: o += [move(s.model, M((0, 4.0 + .3 * sin(t * 3), 0), A(0, .5 * sin(t * 1.4), 0)), 1.35)]
        elif t < b: u = (t - a) / (b - a); j = shake(t, (.05 + .22 * u) if i < 2 or last else .1, 40); z = u if last else 0; o += [move(s.model, M((j[0], 4.0 + j[1], 0), A(0, .1 * sin(t * 40) * u, .06 * sin(t * 33) * u)), 1.35 * (1 + .10 * u * last))]
        else: q = t - b; o += [man(k, (0, 0, 0), .6 * sin(q * 3) if last else 0, dance(t, s.tune.bpm, i) if last or i < 2 else idle(t), None, scale=1.35 * back(q / .25, 1.8) if i < 2 or last else 1.35 * back((q + .06) / .14, 1.6)), bits(i, 30 if i < 2 or last else 12, q, (0, 4, 0), 11, 10, cols=(ICES[s.ice]['c'], 'ffffff', ICES[s.ice]['trim']), size=.7)]; o += [confetti(i, 110, q, (-9, 9, 0, 16, -5, 6))] if last else []
        cam = camera((0, 6.6, -20.5 + 5.5 * inn(z)), (0, 4.0 - .4 * z, 0), 47); img = shoot(rows(*o), cam, studio_light(1 - .45 * z), center=(0, 4, 0), radius=22, fog=((1, 1, 1), 0, 0), dark=.30 + .4 * z); return flash(img, (.9 if last else .35) * clamp(1 - (t - b) / (.35 if last else .12))) if t >= b else img
    def over(s, img, t):
        i = s.now(t); a, b, c = s.at[i]; last = i == len(s.at) - 1; I = ICES[s.ice]; k = s.got[i]
        if t < s.at[0][0]: hook(img, t, s.hook, 1.9, 1440, 74); label(img, I['name'].upper(), 540, 330, 84, 'b'); return img
        open_ = t >= b; done = last and t > b + .9; done or label(img, f'TRY {i + 1}', 540, 320, 92, 'w', 1 + .2 * clamp(1 - (t - a) / .12)); spent = s.spent[i]; w = text_w(f'{spent:,}', 56) + 90; flake(img, 540 - w / 2 + 26, 1475, 58); label(img, f'{spent:,}', 540 + 36, 1475, 56, 'b')
        if open_: r = SKINS[k]['rarity']; z = back((t - b) / .16, 1.8); label(img, nm(k), 540, 1290, 88 if not last else 108, 'y' if last else 'w', z, fit=880); label(img, f"{r.upper()}  {SKINS[k]['odds']}%", 540, 1385, 56, 'y' if last else 'w', z)
        if done: cap(img, t, f'ONLY *{i + 1}* TRIES' if i < 14 else f'IT TOOK *{i + 1}* TRIES', 326, 96, t0=b + .9)
        return img

# ---------------------------------------------------------------- 8. left or right, five times. One side always melts
class Pick(Short):
    idea, tunes = 'pick', ('trap', 'sneak', 'chase', 'epic', 'house')
    hooks = ('LEFT OR RIGHT?|PICK ~FAST', 'PICK A SIDE|*5* TIMES', 'ONLY *1* IN *32*|SURVIVE ALL 5', 'ARE YOU *LUCKY?*|PICK A SIDE')
    def plan(s):
        who_ = s.cast(10); s.rounds, t = [], 0.; s.sun = s.any(PLAIN_SUNS[:5])
        for i in range(5):
            q = (3.1, 2.5, 2.3, 2.1, 2.6)[i]; bad = int(s.r.integers(2)); s.rounds.append((t, t + q, t + q + 1.25, bad, who_[2 * i:2 * i + 2], s.any((-1, 1)))); s.on(t, whoosh(.25)); n = int(q / .16); [s.on(t + .5 + (q - .5) * (j / n) ** .8, tick(1., j % 2 == 0), v=.3) for j in range(n)]
            s.on(t + q, zap(.6, .3), sizzle(.6), v=.5); s.on(t + q + .3, splash(), v=.6); s.on(t + q + .1, ding('E6'), v=.4); s.talk(t + q - .05, s.any(('nooo', 'why', 'oh no', 'not me')), 420, .8); s.talk(t + q + .45, s.any(('phew', 'yes', 'haha', 'lucky me')), 330, .8); t += q + 1.25
        s.dur = t + 2.4; s.on(t, crash(), brass('C4', .6), brass('G4', .6), v=.4); s.title = s.any(('Left or right?', 'Pick a side 5 times', 'Did you survive all 5?', 'Only 1 in 32 survive this'))
    def now(s, t): return next(((i, r) for i, r in enumerate(s.rounds) if t < r[2]), (4, s.rounds[4]))
    def draw(s, t):
        i, (t0, t1, t2, bad, two, d) = s.now(t); q = t - t0; X = (3.8, -3.8); o = [place(s.place)]; hot = t - t1; sw_ = X[0] * cos((q ** 1.35) * 3.2 * d + (0 if d > 0 else pi)) if hot < 0 else X[bad]; s.sw = sw_
        o.append(B((.5, 5.2, .5), (0, 2.6, 3.5), 'dfeaff')); o.append(B((.24, .08, 16), (0, .04, -2), 'b4cff2'))
        for k in (0, 1):
            y = 11 * (1 - out((q - .04 * k) / .26)) if q < .4 and i else 0; p = (X[k], 0, 0)
            if hot > 0 and k == bad: o.append(melting(two[k], p, 0, hot / .7, t, SCARED(m=.62), 1.) if hot < .7 else puddle(p, 1.05, hat=on_puddle(two[k]), t=t))
            elif hot > .35: o.append(man(two[k], p, .3 * sin(t * 3), cheer(t, .8), HAPPY(abs(sin(t * 9))), scale=1.05))
            else: near = abs(sw_ - X[k]) < 3.4; o.append(man(two[k], p, 0, panic(t + k) if near and q > .4 else idle(t + k), SCARED((clamp(sw_ * .2, -1, 1), .6)) if near else calm((clamp((sw_ - X[k]) * .2, -1, 1), .5)), lift=y, scale=1.05))
        r = 3.1 if hot < 0 else 3.5; o.append(disc((sw_, .06, 0), r)); sy = 10.3 + .25 * sin(t * 3); o.append(sun_at((sw_ * .28, sy, 14), .215, 'grin', s.sun, t, talk=.4 + .5 * abs(sin(t * 12)) if 0 < hot < .9 else 0, look=(-sw_ * .22, -.9), tilt=.2))
        s.cam = camera((0, 10.5, -25.5 + .7 * clamp(1 - hot / .2) * (hot > 0)), (0, 5.0, 2), 47); img = s.shoot(rows(*o), s.cam, 2, 20); return beam(img, s.cam, (sw_ * .28, sy, 10), (sw_, 0, 0), r, 1. if hot < 0 else 1.25)
    def over(s, img, t):
        i, (t0, t1, t2, bad, two, d) = s.now(t); fin = s.rounds[4][2]
        for k in range(5): ok = t >= s.rounds[k][1]; x = 540 + (k - 2) * 92; card(img, x, 306, 66, 66, '2fae4e' if ok else 'ffffff' if k == i else '14245a', .95, 33, 'ffffff', 5, 1 + .3 * clamp(1 - (t - s.rounds[k][1]) / .2) if ok else 1); label(img, str(k + 1), x, 306, 40, 'w', sw=3, shade=1)
        if t >= fin: return cap(img, t, 'STILL ALIVE?|THAT IS *1* IN *32*', 1440, 88, t0=fin, x=510, maxw=840)
        for k, n in ((0, 'LEFT'), (1, 'RIGHT')): x = (232, 772)[k]; gone = t >= t1 and k == bad; safe = t >= t1 and not gone; label(img, 'SAFE!' if safe else 'MELTED' if gone else n, x, 1300, 76, 'g' if safe else 'r' if gone else 'w', back((t - t0 - .1) / .2) * (1.12 if safe else 1))
        if i == 0 and t < 2.1: hook(img, t, s.hook, 2.0, 1465, 84)
        elif t < t1: timebar(img, 1 - (t - t0) / (t1 - t0), 1430, 620)
        return flash(img, .35 * clamp(1 - (t - t1) / .15)) if t >= t1 else img

# ---------------------------------------------------------------- 9. types of players. Each one is a short scene: q is the time since it started, u goes from 0 to 1
SHADE = dict(c='4a78c8', emit=0., h=.06)
def g_afk(s, q, u, a, b): m = clamp((q - 2.1) / .9); x = lerp(8, 0, ease(q / 1.7)); f = rows(bar(.6, .13, -.5, 1.34, -1.1, COAL), bar(.6, .13, .5, 1.34, -1.1, COAL), carrot(), mouth(.34, .22 + .12 * sin(q * 3), .7)); return [man(a, (0, 0, 0), 0, idle(q, .5), f, lean=A(.1, 0, .12 * sin(q * 1.3))) if m <= 0 else melting(a, (0, 0, 0), 0, m, q, f) if m < 1 else puddle((0, 0, 0), 1., hat=on_puddle(a), t=q)], (x, 3., 1.), [('Z Z Z', 640, 620, 0, 9)]
def g_hider(s, q, u, a, b): f = SCARED((clamp(sin(q * 2.2) * 1.4, -1, 1), .7), sweat=q > 1.4) if q > .8 else SMUG(); return [man(a, (0, 0, 1.6), 0, idle(q * 2), f, scale=1.2), move(cane(0, 0), M((.0, 0, -1.6)), .78)], (4.5 * sin(q * 1.5), 2.6, .5), [("HE CAN'T SEE ME", 540, 600, .5, 3.2)]
def g_traitor(s, q, u, a, b):
    push = clamp((q - 1.35) / .35); x = lerp(-1.2, -4.5, out(push)); m = clamp((q - 2.0) / .8); f = SMUG() if q > 1.1 else HAPPY(0.); arm = {'r': reach(1, 2.3 if .2 < push < 1 or 1.2 < q < 1.9 else 1.2, -.2, -.9)}
    return [disc((2.2, .05, 0), 4.6, **SHADE), man(a, (3.0 - 1.4 * sin(pi * clamp((q - 1.2) / .6)), 0, 0), 0, idle(q), f, pose=arm), man(b, (x, 0, 0), 0, panic(q) if q > 1.4 else idle(q + 1), SCARED(m=.62) if q > 1.4 else HAPPY(0.), lean=A(0, 0, .5 * sin(pi * push))) if m <= 0 else melting(b, (-4.5, 0, 0), 0, m, q, SCARED(m=.62), .9)], (-4.5, 2.9, clamp((q - 1.5) * 4)), [('YOU ARE MY|BEST FRIEND', 330, 610, .1, 1.3), ('OOPS', 300, 640, 2.1, 9)]
def g_greedy(s, q, u, a, b):
    n = 6; fall = clamp((q - 2.2) / .5); w = .10 * sin(q * 5) * (1 + q); st = [M((w * j * .5 + fall * (1.2 + j * .8) * (1 if j % 2 else -1), max(-2.6, .5 + j * 1.55 - 14 * fall * fall * (j + 1) / n), -2.0 - fall * j * .4), A(0, j, w * (1 + 8 * fall))) for j in range(n)]
    return [man(a, (lerp(4.4, 0, ease(q / 1.9)), 0, 0), 0, hop(q, 2.6, .55, 1) if q < 1.9 else panic(q) if fall < 1 else idle(q), SAD() if fall >= 1 else SCARED(m=.5) if q > 1.7 else MAD(talk=.3), pose=HOLD if fall < .2 else None, carry=rows(*[move(CRY, m, .55) for m in st]))], (0, 0, 0), [('ALL OF THEM|ARE *MINE*', 600, 560, .2, 1.8)]
def g_dancer(s, q, u, a, b): m = .78 * ease(q / 3.4); y, sq, j = dance(q, s.tune.bpm, s.seed); return [puddle((0, 0, 0), .3 + 1.0 * m, t=q), man(a, (0, 0, 0), .4 * sin(q * 4), (y * (1 - m), sq, j), HAPPY(abs(sin(q * 8))) if m < .5 else COOL(), scale=1.15, sq=(1 + .35 * m, 1 - m, 1 + .35 * m))], (0, 3.2, 1.), [('WORTH IT', 540, 640, 1.9, 9)]
def g_hero(s, q, u, a, b):
    x = lerp(9.5, 2.6, ease(q / 1.3)); m = clamp((q - 1.75) / .8); return [puddle((-2.4, 0, 0), .95, water_eyes((clamp((x + 2) * .2, -1, 1), .3), m=.6 * abs(sin(q * 9)) * (q < 1)), hat_of(b), q), man(a, (x, 0, 0), 0 if q > 1.3 else .7, hop(q, 3.2, 1.) if q < 1.3 else panic(q), HAPPY(.6) if q < 1.45 else SCARED(m=.62)) if m <= 0 else melting(a, (2.6, 0, 0), 0, m, q, SCARED(m=.62)) if m < 1 else puddle((2.6, 0, 0), .95, water_eyes((-.8, .2), .3), hat_of(a), q)], (2.6, 3., clamp((q - 1.35) * 5)), [("I'LL SAVE YOU", 640, 560, .15, 1.4), ('THANKS...', 350, 700, 2.7, 9)]
def g_screamer(s, q, u, a, b): r = 4.6; an = q * 5.2; return [man(b, (0, 0, 0), .3 * sin(q), idle(q), calm((sin(an + 1.5), .2))), man(a, (r * cos(an), 0, r * sin(an) * .9), -an, hop(q, 4.2, .8), SCARED(m=.75), pose={'l': M((0, .15, 0), A(0, 0, -2.4)), 'r': M((0, .15, 0), A(0, 0, 2.4))}, scale=.95)], (0, 0, 0), [('AAAAAAAA', 540, 590, .1, 2.2), ('IT IS NOT EVEN|OUR TURN', 540, 600, 2.3, 9)]
def g_pro(s, q, u, a, b): k = int(q / .85); f = (q / .85) % 1; side = 1 if k % 2 else -1; x = -side * 3.4 * ease(f / .3) + side * 3.4 * (1 - ease(f / .3)); return [man(a, (x, .9 * sin(pi * clamp(f / .3)), 0), 0, idle(q), COOL(), lean=A(0, 0, .28 * sin(pi * clamp(f / .3)) * side), scale=1.1)], (side * 3.4, 2.7, 1. if f > .15 else 0), [('TOO EASY', 540, 610, 1.2, 9)]
def g_copy(s, q, u, a, b): act = lambda t: dance(max(0, t), 116, int(max(0, t) / .9) + s.seed); return [man(a, (2.9, 0, 0), .2 * sin(q * 3), act(q), COOL()), man(a, (-2.9, 0, 1.), .2 * sin((q - .3) * 3), act(q - .3), HAPPY(0.), scale=.82)], (0, 0, 0), [('STOP THAT', 690, 560, .8, 1.9), ('STOP THAT', 370, 660, 2.0, 9)]
def g_lagger(s, q, u, a, b): k = int(q / .42); r = np.random.default_rng(s.seed + k); m = clamp((q - 2.7) / .6); p = (r.uniform(-4.5, 4.5), r.choice((0, 0, 3.)), r.uniform(-1, 3)); return [man(a, p, r.uniform(-1.5, 1.5), hop(.3), SCARED(m=.4) if k % 2 else calm()) if m <= 0 else puddle((0, 0, 0), 1., water_eyes(), hat_of(a), q)], (p[0] * (m <= 0), 3., .6 if k > 2 else 0), [('MY *PING* IS 900', 540, 560, .2, 9)]
TYPES = {'THE AFK': g_afk, 'THE HIDER': g_hider, 'THE TRAITOR': g_traitor, 'THE GREEDY ONE': g_greedy, 'THE DANCER': g_dancer, 'THE HERO': g_hero, 'THE SCREAMER': g_screamer, 'THE PRO': g_pro, 'THE COPYCAT': g_copy, 'THE LAGGER': g_lagger}
class Types(Short):
    idea, tunes = 'types', ('silly', 'bounce', 'trap', 'sneak', 'house')
    hooks = ('WHICH ONE|ARE *YOU?*', 'TAG A FRIEND|WHO DOES *THIS*', 'EVERY LOBBY|HAS *THESE*', 'WE ALL KNOW|SOMEONE LIKE *THIS*')
    LEN = 3.7
    def plan(s):
        plain = [k for k in SKINS if who(k).plain and not covered(k)]; s.gags = []; own = [k for k in plain if SKINS[k]['ice'] == s.crew]
        for i, n in enumerate(s.some([*TYPES], 5)): two = s.some(plain, 2); s.gags.append((i * s.LEN, n, (own or two)[i % len(own or two)] if own and i == 0 else two[0], two[1]))
        for t, n, a, b in s.gags:
            s.on(t, whoosh(.25), clap(.7), v=.5); p = float(s.r.uniform(290, 460)); f = TYPES[n]
            for w, _, _, t0, _ in f(s, .1, 0, a, b)[2]: s.talk(t + t0 + .05, 'aaaaa aaaaa aaaaa' if 'AAA' in w else w.replace('Z', 'zu').replace('|', ' '), p * (1.4 if 'AAA' in w else 1), .9, rate=.7 if 'Z' in w else 1.)
            for q, x, v in {g_afk: ((2.1, sizzle(.8), .6), (2.7, splash(), .6)), g_hider: ((.9, crickets(2.4), .8),), g_traitor: ((1.35, whoosh(.3), .7), (1.4, scream(560, .6), 1.4), (2.0, sizzle(.7), .6), (2.4, splash(), .6)), g_greedy: ((1.7, riser(.5), .3), (2.3, crack(), .6), (2.4, crash(.6), .5), (2.7, trombone(.8, 2), .5)), g_dancer: ((.2, sizzle(3.), .4),), g_hero: ((1.75, sizzle(.7), .6), (2.1, splash(), .6)), g_screamer: ((2.25, scratch(), .8),), g_pro: tuple((j * .85, whoosh(.25, k=j), .5) for j in range(4)), g_copy: ((1.95, pop(), .5),), g_lagger: (*[(j * .42, zap(.5, .12), .4) for j in range(7)], (2.7, splash(), .6))}[f]: s.on(t + q, x, v=v, bus='fx')
        s.dur = 5 * s.LEN + .9; s.on(5 * s.LEN, crash(.6), v=.4); s.title = s.any(('Which player are you?', "Types of players in Don't Melt!", 'Every lobby has these', 'Tag a friend who does this'))
    def now(s, t): i = min(4, int(t / s.LEN)); return i, s.gags[i], min(t - i * s.LEN, s.LEN)
    def cuts(s): return [(t + 2.25, t + 3.3) for t, n, *_ in s.gags if n == 'THE SCREAMER']
    def draw(s, t):
        i, (t0, n, a, b), q = s.now(t); o, (bx, br, amt), _ = TYPES[n](s, q, q / s.LEN, a, b); sy = 10.9 + .25 * sin(t * 3); sx = clamp(bx * .3, -1.8, 1.8); cam = camera((0, 10.6 + .5 * clamp(1 - q / .25), -26 + 1.2 * q / s.LEN), (0, 4.2, 2), 47); on_ = amt > 0
        img = s.shoot(rows(place(s.place), *o, sun_at((sx, sy, 15), .205, 'grin', 'Sunny', t, look=(-bx * .15, -.9), tilt=.2, talk=.5 * abs(sin(t * 10)) * (amt > .9)), disc((bx, .05, 0), br, emit=.75 * amt) if on_ else None), cam, 2, 20); return beam(img, cam, (sx, sy, 11), (bx, 0, 0), br, .95 * amt) if on_ else img
    def over(s, img, t):
        i, (t0, n, a, b), q = s.now(t)
        if t >= 5 * s.LEN: return cap(img, t, 'WHICH ONE|ARE *YOU?*', 1440, 116, t0=5 * s.LEN, x=510)
        for w, x, y, a0, a1 in TYPES[n](s, q, q / s.LEN, a, b)[2]: bubble(img, q, w.replace('|', '\n').replace('*', ''), x, y, 54, a0, a1)
        if t < 1.5: hook(img, t, s.hook, 1.4, 1460, 92)
        else: k = back((q - (1.55 if i == 0 else 0)) / .2, 2.2); card(img, 510, 1465, min(860, text_w(n, 84) + 110), 150, 'e0203a', .95, 40, 'ffffff', 8, k); label(img, n, 510, 1465, 84, 'w', k, fit=760)
        return img

# ---------------------------------------------------------------- 10. a countdown to number one
class Top(Short):
    idea, tunes = 'top', ('house', 'trap', 'epic', 'bounce', 'lofi')
    hooks = ('NUMBER *1* IS|MY FAVORITE', 'TOP *5*|DO YOU AGREE?', 'WAIT FOR|NUMBER *1*', 'RANKED FROM|5 TO *1*')
    def plan(s):
        if s.crew in ICES: ks = sorted(ICES[s.crew]['skins'], key=lambda k: -SKINS[k]['odds']); s.name = f"{ICES[s.crew]['name'].upper()}"; s.title = s.any((f"Every {ICES[s.crew]['name']} skin, common to rare", f"The rarest skin in {ICES[s.crew]['name']}")); s.sub = [f"{SKINS[k]['rarity'].upper()}  {SKINS[k]['odds']}%" for k in ks]; s.real = 1
        elif s.r.random() < .4: ks = s.some([*SUNS], 5); s.name = 'SUN SKINS'; s.title = s.any(('Top 5 Sun skins', 'Which Sun would you pick?')); s.sub = [''] * 5; s.real = 0
        else: ks = s.some(STARS, 5); s.name = 'RARE SKINS'; s.title = s.any(('Top 5 rare skins', 'Do you agree with number 1?')); s.sub = [SKINS[k]['rarity'].upper() for k in ks]; s.real = 0
        s.ks = ks; t = 1.5; s.at = []
        for i in range(5): d = 2.5 if i < 4 else 4.2; s.at.append((t, t + d)); s.on(t, whoosh(.3), boom(.7, 70, .5), v=.6); s.on(t + .12, ding(('C5', 'D5', 'E5', 'G5', 'C6')[i]), v=.6); t += d
        s.on(s.at[4][0] - 1.1, riser(1.1), v=.5); s.on(s.at[4][0], crash(), brass('C4', .8), brass('E4', .8), brass('G4', .8), v=.5); s.talk(s.at[4][0] + .4, 'number one baby', 380); s.dur = t; s.c = s.some(('58c4ff 3aa0ee', 'ff8fb8 f06a9c', 'ffc94d f7a823', '8be36b 62c544', 'b98cff 9562ee', '5fe0cf 35bfae', 'ff8a5c f2683a'), 5)
    def now(s, t): return next((i for i, a in enumerate(s.at) if t < a[1]), 4)
    def one(s, k, t, i, scale): return sun_at((0, 6.6, 2), .215 * scale / 1.3, 'grin', k, t) if k in SUNS and k not in SKINS else man(k, (0, 1.5, 0), .55 * sin(t * 1.7), dance(t, s.tune.bpm, i + s.seed), None, scale=scale)
    def draw(s, t):
        i = s.now(t); a, b = s.at[i]
        if t < s.at[0][0]: c1, c2 = s.c[4].split(); o = [studio(c1, c2, mixc(c1, 'ffffff', .55), y=6.)]; o += [move(s.one(k, t, j, .74), M(((1 - j % 3) * 4.2 if j < 3 else (.5 - (j - 3)) * 4.2, 0, -4 if j < 3 else 4))) for j, k in enumerate(s.some_)]; return shoot(rows(*o), camera((0, 9.5, -29), (0, 3.6, 0), 47), studio_light(), center=(0, 4, 0), radius=22, fog=((1, 1, 1), 0, 0), dark=.3)
        q = t - a; c1, c2 = s.c[i].split(); w = back(q / .28, 1.3); last = i == 4; o = [studio(c1, c2, mixc(c1, 'ffffff', .55), q * .8 if last else 0, y=6.5), B((1.5, 7.4, 7.4), (0, .75, 0), 'ffffff', A(0, 0, pi / 2), type=2, bevel=.2), B((.5, 7.6, 7.6), (0, 1.2, 0), 'ffcd3c' if last else c2, A(0, 0, pi / 2), type=2, bevel=.1), move(s.one(s.ks[i], t, i, 1.3), M((lerp(14, 0, w), 0, 0)))]
        if last: o.append(confetti(i, 110, q, (-9, 9, 0, 16, -5, 6)))
        img = shoot(rows(*o), camera((0, 7.4, -21.5 + (1.6 * ease(q / 3) if last else 0)), (0, 3.6, 0), 47), studio_light(), center=(0, 4, 0), radius=22, fog=((1, 1, 1), 0, 0), dark=.3); return flash(img, (.8 if last else .3) * clamp(1 - q / .18))
    @property
    def some_(s): return s.ks
    def over(s, img, t):
        i = s.now(t); a, b = s.at[i]; q = t - a
        if t < s.at[0][0]: hook(img, t, s.hook, 1.4, 1440, 92); return label(img, s.name, 540, 325, 92, 'y', fit=880)
        n = 5 - i; k = s.ks[i]; name = (SUNS if k in SUNS and k not in SKINS else SKINS)[k]['name'].upper(); z = back(q / .22, 2.4); label(img, f'#{n}', 200, 380, 190 if n > 1 else 230, 'y' if n == 1 else 'w', z, -.10); label(img, name, 510, 1310, 100 if n > 1 else 116, 'y' if n == 1 else 'w', back((q - .12) / .2), fit=850)
        if s.sub[i]: label(img, s.sub[i], 510, 1415, 58, 'b', back((q - .22) / .2))
        return img

IDEAS = {c.idea: c for c in Short.__subclasses__()}
def make(short, path): # the whole video as a file
    wav = path + '.wav'; short.sound(wav); n = int(round(short.end * FPS)); y = np.empty(W * H * 3 // 2, np.uint8)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-threads', '1', '-filter_threads', '1', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-threads', '1', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '21', '-maxrate', '14M', '-bufsize', '20M', '-g', '60', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
    for i in range(n): f = short.frame(i / FPS); _lib.yuv(fp(f), W, H, fp(y)); p.stdin.write(y)
    p.stdin.close(); assert p.wait() == 0; os.remove(wav); return path
if __name__ == '__main__': # ideas.py menu | ideas.py make file.mp4 '{"seed": 1, "idea": "melt"}'
    import json, sys
    if sys.argv[1] == 'menu': print(json.dumps(dict(ideas={k: dict(tune=c.tunes, hook=c.hooks) for k, c in IDEAS.items()}, place=MAPS, sky=list(SKY), crew=['mix', *ICES])))
    else: job = json.loads(sys.argv[3]); v = IDEAS[job.pop('idea')](job.pop('seed'), **job); make(v, sys.argv[2]); print(json.dumps(dict(title=v.title)))
