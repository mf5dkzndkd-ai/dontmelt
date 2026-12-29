# Checks the whole robot against a pretend internet. Run: python test.py     (python test.py videos also draws pictures of every kind of video)
import os, sys, json, random, tempfile, datetime as dt
os.environ['DATA'] = os.environ['TMPDIR'] = tempfile.mkdtemp(); os.environ['NO_WORK'] = '1'
import brain, robot
MENU = robot.menu(); now = dt.datetime(2026, 12, 30, 6, 0, tzinfo=brain.ZONE)

# ---- planning: ten a day, never too close, filled a day ahead, also around the clock change
for day, n in ((dt.datetime(2026, 12, 30, 6, 0, tzinfo=brain.ZONE), 10), (dt.datetime(2027, 3, 13, 23, 0, tzinfo=brain.ZONE), 10), (dt.datetime(2026, 12, 30, 15, 0, tzinfo=brain.ZONE), 4)):
    f = brain.free_slots([], day, n); assert len(f) == n, (day, n, len(f)); assert all(dt.timedelta(minutes=20) < t - day <= dt.timedelta(hours=24) for t in f) and f == sorted(f)
    assert brain.free_slots([dict(at=t.isoformat(), idea='melt') for t in f], day, n) == []
half = [dict(at=t.isoformat(), idea='melt') for t in brain.free_slots([], now, 10)]; assert len(brain.free_slots(half, now, 5)) == 0 and len(brain.free_slots(half[:4], now, 10)) == 6

# ---- learning: 30 days in which people love "race" on YouTube and TikTok, and "chase" music
rng = random.Random(4); posts, t = [], now - dt.timedelta(days=30); real = {i: 100 for i in MENU['ideas']}; real['race'] = 900; real['odd'] = 15
while t < now:
    for s in brain.free_slots(posts, t, 10):
        p = dict(brain.decide(posts, t, s, MENU, rng), at=s.isoformat(), seed=len(posts)); p.setdefault('title', p['idea']); posts.append(p); assert set(brain.FIELDS) <= set(p), p
    t += dt.timedelta(hours=4)
    for p in posts:
        if brain.when(p) < t: v = int(real[p['idea']] * (2 if p['tune'] == 'chase' else 1) * random.Random(p['seed']).lognormvariate(0, .5)); [p.update({k: dict(id='x', stats=dict(views=v, likes=v // 30))}) for k in ('youtube', 'tiktok')]
days = {}
for p in posts: days.setdefault(brain.when(p).date(), []).append(p)
whole = [d for d in days.values() if len(d) == 10]; assert len(whole) >= 28 and max(map(len, days.values())) == 10
assert {p['idea'] for p in posts[:10]} == set(MENU['ideas']), 'the first ten are one of each'
assert all(sum(q['idea'] == p['idea'] for q in d) <= 3 for d in days.values() for p in d); order = sorted(posts, key=brain.when); assert all(a['idea'] != b['idea'] for a, b in zip(order, order[1:])), 'never the same twice in a row'
late = [p for p in posts if brain.when(p) > now - dt.timedelta(days=10)]; share = {i: sum(p['idea'] == i for p in late) for i in real}; assert share['race'] == max(share.values()) and share['race'] > 3 * share['odd'], share; assert share['odd'] >= 1, 'still tries the rest'
two = [p for p in posts if p.get('part2')]; assert two and len({p['part2'] for p in two}) == len(two) and all(p['title'].endswith(' (part 2)') for p in two)
like = brain.taste(posts, brain.scores(posts, now), 'idea', 'tiktok'); assert max(like, key=lambda k: like[k][0]) == 'race' and min(like, key=lambda k: like[k][0]) == 'odd'

# ---- the pretend internet
class R:
    def __init__(s, code=200, j=None, **h): s.status_code, s.j, s.headers = code, j, h
    def json(s):
        if s.j is None: raise ValueError
        return s.j
seen, broken = [], set()
def call(method, url, **k):
    d = k.get('data'); sent = len(d.read()) if hasattr(d, 'read') else None; seen.append((method, url.split('?')[0], k, sent)); h = k.get('headers', {}); q = (k.get('json') or {}).get('query', '')
    if url.endswith('/device/code'): return R(200, dict(device_code='D', user_code='ABCD-EFGH', verification_url='https://www.google.com/device', interval=0, expires_in=900)) if d['client_id'] == 'good' else R(401, dict(error='invalid_client'))
    if url.endswith('/token'): return R(400, dict(error='authorization_pending')) if 'device_code' in d and 'typed' not in broken else R(400, dict(error='invalid_grant')) if 'signed out' in broken else R(200, dict(access_token='A', refresh_token='F'))
    if url.endswith('/channels'): return R(200, dict(items=[dict(snippet=dict(title='My channel'))]))
    if '/upload/youtube' in url: assert h['Authorization'] == 'Bearer A'; return R(400, dict(error=dict(message='x', errors=[dict(reason='uploadLimitExceeded')]))) if 'youtube' in broken else R(200, {}, Location='https://up.example/1')
    if url.startswith('https://up.example'): assert sent == int(h['Content-Length']) > 1000; return R(200, dict(id=f'yt{len(seen)}'))
    if url.endswith('/youtube/v3/videos'): return R(200, dict(items=[dict(id=i, status=dict(privacyStatus='private' if 'private' in broken else 'public'), statistics=dict(viewCount='70', likeCount='3', commentCount='1')) for i in k['params']['id'].split(',')]))
    if url.startswith('https://uploads.buffer.com'): assert sent == int(h['Upload-Length']) and h['Upload-Metadata'].startswith('filename dmlkZW8ubXA0,organizationId '); return R(201, dict(id='asset', status='ready'))
    if h.get('Authorization') != 'Bearer key': return R(401, {})
    if 'organizations' in q: return R(200, dict(data=dict(account=dict(organizations=[dict(id='org')]))))
    if 'channels(' in q: return R(200, dict(data=dict(channels=[dict(id='i', name='insta', service='instagram'), dict(id='tt', name='@me', service='tiktok')])))
    if 'createPost' in q: assert 'mode: customScheduled' in q and 'isBrandOrganic: true' in q and robot.OWNER in q and '16+' in q; return R(200, dict(data=dict(createPost=dict(message='Too many posts') if 'tiktok' in broken else dict(post=dict(id=f'tt{len(seen)}')))))
    if 'metrics' in q: assert 'dueAt: {start: "20' in q and 'field: dueAt, direction: desc' in q; return R(200, dict(data=dict(posts=dict(edges=[dict(node=dict(id=p['tiktok']['id'], status='error' if 'refused' in broken else 'sent', metrics=[dict(type='views', value=500), dict(type='likes', value=9)])) for p in robot.load()['posts'] if p.get('tiktok', {}).get('id')], pageInfo=dict(endCursor=None, hasNextPage=False)))))
    raise AssertionError(url)
robot.call = call
def pretend(job): p = os.path.join(robot.TMP, 'v.mp4'); open(p, 'wb').write(b'0' * 5000); job.setdefault('title', 'A video'); return p
real_make, robot.make = robot.make, pretend

# ---- the page: password, wrong keys, connecting, then the videos go out by themselves
import app; web = app.app.test_client(); post = lambda **f: web.post('/', data=f, follow_redirects=True); text = lambda r: r.get_data(as_text=True)
assert 'Choose a password' in text(web.get('/')) and web.get('/status').status_code == 403 and web.get('/test.mp4').status_code == 404
assert 'at least 8' in text(post(do='password', password='short')); assert 'Not connected yet' in text(post(do='password', password='long enough'))
other = app.app.test_client(); assert 'Log in' in text(other.get('/')); other.post('/', data=dict(do='password', password='steal it now')); assert 'Log in' in text(other.get('/')); other.post('/', data=dict(do='buffer', key='key')); assert 'buffer' not in robot.load(), 'nobody gets in without the password'
assert other.post('/', data=dict(do='login', password='nope nope')).status_code == 403; assert 'Not connected yet' in text(other.post('/', data=dict(do='login', password='long enough'), follow_redirects=True))
robot.kick = lambda: None
assert 'did not take that key' in text(post(do='buffer', key='wrong')); assert '@me' in text(post(do='buffer', key=' key '))
assert 'did not take that ID' in text(post(do='google', id='bad', secret='x')); assert 'ABCD-EFGH' in text(post(do='google', id='good', secret='x')); web.get('/status'); assert 'google' not in robot.load()
broken.add('typed'); 
with robot.state() as s: s['google_wait']['next'] = 0
web.get('/status'); assert robot.load()['google']['channel'] == 'My channel' and 'google_wait' not in robot.load(); broken.clear()
robot.work(); assert robot.words(dict(title='Which one?', seed=1), 'tiktok').startswith('Which one? ') and robot.words(dict(title='Top 5', seed=1), 'tiktok').startswith('Top 5. '); p = robot.load()['posts']; assert 5 <= len(p) <= 10 and all(x['youtube']['id'] and x['tiktok']['id'] for x in p), p; k = len(seen); robot.work(); assert len(robot.load()['posts']) == len(p) and not any('upload' in u for _, u, *_ in seen[k:]), 'nothing is posted twice'
b = next(k['json'] for m, u, k, _ in seen if '/upload/youtube' in u); assert b['status']['privacyStatus'] == 'private' and b['status']['publishAt'].endswith('Z') and len(b['snippet']['title']) <= 100 and robot.OWNER in b['snippet']['description']
# one platform says no: the other still gets it, it is tried again later, and only there
broken |= {'youtube'}
with robot.state() as s: s['posts'] = s['posts'][:-1]
robot.work(); x = robot.load()['posts'][-1]; assert x['tiktok']['id'] and 'enough for today' in x['youtube']['error'] and 'enough for today' in text(web.get('/')); broken.clear()
with robot.state() as s: s['posts'][-1]['tried'] = 0
k = len(seen); robot.work(); assert robot.load()['posts'][-1]['youtube']['id'] and not any('buffer' in u for _, u, *_ in seen[k:])
# the numbers come in
with robot.state() as s:
    s['looked'] = 0
    for i, q in enumerate(s['posts']): q['at'] = (robot.utc() - dt.timedelta(hours=30 + 2 * i)).isoformat()
k = len(seen); robot.numbers(); assert sum('buffer' in u for _, u, *_ in seen[k:]) == 1; assert all(q['youtube']['stats']['views'] == 70 and q['tiktok']['stats']['views'] == 500 for q in robot.load()['posts']); page = text(web.get('/')); assert 'views on YouTube' in page and 'What people like' in page
broken |= {'private', 'refused'}
with robot.state() as s: s['looked'] = 0
robot.numbers(); t = text(web.get('/')); assert 'keeping some videos private' in t and 'did not take some' in t; broken.clear()
broken.add('signed out')
with robot.state() as s: s['looked'] = 0
robot.numbers(); assert 'signed out' in text(web.get('/')); broken.clear()
post(do='pause'); n = len(robot.load()['posts']); robot.work(); assert len(robot.load()['posts']) == n and 'Paused' in text(web.get('/')); post(do='pause'); post(do='many', many='99'); assert robot.load()['per_day'] == 10
assert oct(os.stat(robot.FILE).st_mode)[-3:] == '600'; assert "'refresh'" not in page and '"F"' not in page
print('robot and page: all good')

if 'videos' in sys.argv: # every kind of video, a few different ones, first and last picture and some between
    sys.path.insert(0, os.path.join(robot.HERE, 'machine')); from ideas import IDEAS, np
    for name, C in IDEAS.items():
        for seed in range(6):
            v = C(seed); assert 12 < v.end < 32 and v.title and len(v.title) < 80, (name, seed, v.end)
            for t in np.linspace(0, v.end - .01, 14): f = v.frame(float(t)); assert f.shape == (1920, 1080, 3) and f.std() > 8, (name, seed, t)
        print(name, 'good', flush=True)
