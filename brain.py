# What to make next. Only thinking in here: no internet, no files, so all of it can be tested (see test.py).
import datetime as dt, math, statistics
from zoneinfo import ZoneInfo
ZONE = ZoneInfo('America/Chicago') # the owner's time
FIRST, LAST, AHEAD = 8., 21.5, 23 # the first and the last video of a day, and how many hours ahead videos are made. Less than a day: Buffer's free plan holds ten at a time
FIELDS = ('place', 'sky', 'tune', 'crew', 'hook')

def when(post): return dt.datetime.fromisoformat(post['at'])
def day_slots(day, n): return [dt.datetime.combine(day, dt.time(), ZONE) + dt.timedelta(minutes=round(60 * (FIRST + (LAST - FIRST) * (i / (n - 1) if n > 1 else .5)))) for i in range(n)]
def free_slots(posts, now, n): # the times in the next hours that still need a video
    o = []
    for day in (now.astimezone(ZONE).date(), now.astimezone(ZONE).date() + dt.timedelta(1)):
        taken = [when(p) for p in posts if when(p).astimezone(ZONE).date() == day]
        for t in day_slots(day, n):
            if len(taken) < n and all(abs((t - x).total_seconds()) > 40 * 60 for x in taken) and now + dt.timedelta(minutes=20) < t <= now + dt.timedelta(hours=AHEAD): o.append(t); taken.append(t)
    return o

def points(x): return x.get('views', 0) + 10 * x.get('likes', 0) + 20 * x.get('comments', 0) + 20 * x.get('shares', 0)
def scores(posts, now): # how well each video did next to the others on the same platform: 0 is normal, 1 is twice as good, -1 is half as good
    each = {}
    for k in ('youtube', 'tiktok'):
        pool = [(p, points(p[k]['stats'])) for p in posts if p.get(k, {}).get('stats') and 20 <= (now - when(p)).total_seconds() / 3600 < 45 * 24]
        if len(pool) < 4: continue
        mid = statistics.median(x for _, x in pool); base = mid * .1 + 1
        for p, x in pool: each.setdefault(p['at'], {})[k] = max(-3., min(3., math.log2((x + base) / (mid + base))))
    return each
def taste(posts, score, field, platform=None): # what people like: {'melt': (score, how many videos)}. Few videos: the score stays close to 0
    o = {}
    for p in posts:
        s = score.get(p['at'], {}); s = [s[platform]] if platform in s else [] if platform else list(s.values())
        if s and p.get(field): o.setdefault(p[field], []).append(sum(s) / len(s))
    return {k: (sum(v) / (len(v) + 3), len(v)) for k, v in o.items()}
def choose(rng, options, like): # mostly what people like. One in five times anything, or it would never find out about the rest
    options = list(options)
    return rng.choice(options) if rng.random() < .2 else rng.choices(options, [math.exp(1.5 * like.get(o, (0, 0))[0]) for o in options])[0]

def decide(posts, now, slot, menu, rng): # menu: {'ideas': {idea: {'tune': [...], 'hook': [...]}}, 'place': [...], 'sky': [...], 'crew': [...]}
    score = scores(posts, now); near = sorted(posts, key=lambda p: abs((when(p) - slot).total_seconds()))[:2]; today = [p['idea'] for p in posts if when(p).astimezone(ZONE).date() == slot.astimezone(ZONE).date()]
    ok = [i for i in menu['ideas'] if today.count(i) < 3 and i not in [p['idea'] for p in near]] or list(menu['ideas']); used = {p['idea'] for p in posts}; new = [i for i in ok if i not in used]
    # something that did twice as well as normal gets a second part with the same look, once
    done = {p.get('part2') for p in posts}; best = sorted((p for p in posts if p['at'] not in done and not p.get('part2') and score.get(p['at']) and (now - when(p)).days < 10 and p['idea'] in ok), key=lambda p: -sum(score[p['at']].values()) / len(score[p['at']]))
    if not new and best and sum(score[best[0]['at']].values()) / len(score[best[0]['at']]) >= 1 and sum(bool(p.get('part2')) for p in posts if when(p).astimezone(ZONE).date() == slot.astimezone(ZONE).date()) < 2:
        b = best[0]; return dict(idea=b['idea'], **{f: b[f] for f in FIELDS}, part2=b['at'], title=b['title'].removesuffix(' (part 2)') + ' (part 2)')
    idea = rng.choice(new) if new else choose(rng, ok, taste(posts, score, 'idea')); own = menu['ideas'][idea]; same = [p for p in posts if p['idea'] == idea]
    return dict(idea=idea, **{f: choose(rng, own.get(f) or menu[f], taste(same if f in ('hook', 'tune') else posts, score, f)) for f in FIELDS})
