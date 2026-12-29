# The robot behind the page: makes the next videos, hands them to YouTube and TikTok ahead of time, looks at the numbers.
import base64, os, sys, json, time, random, threading, subprocess, functools, contextlib, traceback, datetime as dt
import requests, brain
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.environ.get('RAILWAY_VOLUME_MOUNT_PATH') or os.environ.get('DATA') or os.path.join(HERE, 'saved'); FILE = os.path.join(DATA, 'state.json'); TMP = os.environ.get('TMPDIR', '/tmp')
GAME, OWNER, LINK = "Don't Melt!", 'winningsmile_yaycool', 'https://www.roblox.com/games/122880377906634'
def utc(): return dt.datetime.now(dt.timezone.utc)
def zulu(t): return t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')

# ---------------------------------------------------------------- what it remembers, in one file
_lock = threading.RLock()
def load():
    try:
        with open(FILE) as f: return json.load(f)
    except FileNotFoundError: return {}
@contextlib.contextmanager
def state(): # with state() as s: change s. It is saved in one go, so a crash can't leave half a file
    with _lock:
        s = load(); yield s; os.makedirs(DATA, exist_ok=True)
        with open(FILE + '.new', 'w', opener=lambda p, f: os.open(p, f, 0o600)) as f: json.dump(s, f)
        os.replace(FILE + '.new', FILE)

# ---------------------------------------------------------------- the internet
class Problem(Exception): pass # something to show on the page, in plain words
def call(method, url, **k): # test.py puts a pretend internet here
    try: return requests.request(method, url, timeout=k.pop('timeout', 60), **k)
    except requests.RequestException as e: raise Problem(f'Could not reach {url.split("/")[2]}: {type(e).__name__}')
def body(r):
    try: return r.json()
    except ValueError: return {}

SCOPE = 'https://www.googleapis.com/auth/youtube'
def google_start(cid, secret): # asks Google for the code the owner types in at google.com/device
    r = call('POST', 'https://oauth2.googleapis.com/device/code', data=dict(client_id=cid, scope=SCOPE)); j = body(r)
    if r.status_code != 200: raise Problem('Google did not take that ID. Check that you copied the whole Client ID, and that its type is "TVs and Limited Input devices".' if j.get('error') in ('invalid_client', 'unauthorized_client') else f"Google said: {j.get('error_description') or j.get('error') or r.status_code}")
    return dict(id=cid, secret=secret, device=j['device_code'], code=j['user_code'], url=j.get('verification_url') or j.get('verification_uri') or 'https://www.google.com/device', every=j.get('interval', 5) + 1, until=time.time() + j.get('expires_in', 1800), next=0)
def google_wait(): # has the owner typed it in yet?
    w = load().get('google_wait')
    if not w or time.time() < w['next']: return
    if time.time() > w['until']:
        with state() as s: s.pop('google_wait', None)
        return
    j = body(call('POST', 'https://oauth2.googleapis.com/token', data=dict(client_id=w['id'], client_secret=w['secret'], device_code=w['device'], grant_type='urn:ietf:params:oauth:grant-type:device_code')))
    if 'refresh_token' in j:
        me = body(call('GET', 'https://www.googleapis.com/youtube/v3/channels', params=dict(part='snippet', mine='true'), headers={'Authorization': 'Bearer ' + j['access_token']})); ch = (me.get('items') or [None])[0]
        with state() as s:
            s.pop('google_wait', None)
            if ch: s['google'] = dict(id=w['id'], secret=w['secret'], refresh=j['refresh_token'], channel=ch['snippet']['title']); s.pop('google_error', None)
            else: s['google_error'] = 'Signed in, but YouTube shows no channel for that account' + (f": {me['error']['message']}" if me.get('error') else '. Make a channel on youtube.com first, then connect again.')
    elif j.get('error') in ('authorization_pending', 'slow_down'):
        with state() as s: s['google_wait']['next'] = time.time() + w['every'] + 5 * (j['error'] == 'slow_down')
    else:
        with state() as s: s.pop('google_wait', None); s['google_error'] = {'access_denied': 'You pressed No on the Google page. Try again.', 'invalid_client': 'Google did not take the Client secret. Copy it again.'}.get(j.get('error'), f"Google said: {j.get('error_description') or j.get('error')}")
def google_token(g):
    r = call('POST', 'https://oauth2.googleapis.com/token', data=dict(client_id=g['id'], client_secret=g['secret'], refresh_token=g['refresh'], grant_type='refresh_token')); j = body(r)
    if 'access_token' not in j: raise Problem('YouTube is signed out. Connect it again below.' if j.get('error') == 'invalid_grant' else f"Google said: {j.get('error_description') or j.get('error') or r.status_code}")
    return {'Authorization': 'Bearer ' + j['access_token']}
def youtube_error(r): e = body(r).get('error', {}); why = ((e.get('errors') or [{}])[0]).get('reason', ''); return {'uploadLimitExceeded': 'YouTube says this channel has uploaded enough for today.', 'quotaExceeded': 'The YouTube limit for today is used up. It starts again tomorrow.', 'youtubeSignupRequired': 'That Google account has no YouTube channel yet.', 'accessNotConfigured': 'Turn on "YouTube Data API v3" in your Google project.'}.get(why) or f"YouTube said: {e.get('message') or r.status_code}"
def youtube_post(g, path, post):
    h = google_token(g); size = os.path.getsize(path); at = zulu(brain.when(post))
    about = dict(snippet=dict(title=f"{post['title']} | {GAME} #shorts"[:100], description=words(post, 'youtube'), tags=['roblox', "don't melt", 'dont melt roblox', 'roblox games', OWNER, 'snowman'], categoryId='20'), status=dict(privacyStatus='private', publishAt=at, selfDeclaredMadeForKids=False))
    r = call('POST', 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', json=about, headers={**h, 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)})
    if r.status_code != 200: raise Problem(youtube_error(r))
    with open(path, 'rb') as f: r = call('PUT', r.headers['Location'], data=f, headers={**h, 'Content-Type': 'video/mp4', 'Content-Length': str(size)}, timeout=600)
    if r.status_code not in (200, 201): raise Problem(youtube_error(r))
    return body(r)['id']
class Word(str): pass # a word of Buffer's own language, written without quotes
def gql(x): # python values the way Buffer wants them written
    if isinstance(x, dict): return '{' + ', '.join(f'{k}: {gql(v)}' for k, v in x.items()) + '}'
    if isinstance(x, list): return '[' + ', '.join(map(gql, x)) + ']'
    return str(x) if isinstance(x, Word) else json.dumps(x, ensure_ascii=False)
def buffer(key, query):
    r = call('POST', 'https://api.buffer.com', json=dict(query=query), headers={'Authorization': 'Bearer ' + key}); j = body(r)
    if r.status_code in (401, 403): raise Problem('Buffer did not take that key. Make a new one and paste it here.')
    if r.status_code == 429: raise Problem('Buffer has had enough requests for now. It tries again later.')
    if j.get('errors') or 'data' not in j: raise Problem('Buffer said: ' + str((j.get('errors') or [{'message': r.status_code}])[0]['message']))
    return j['data']
def buffer_start(key): # finds the TikTok account behind the key
    for o in buffer(key, 'query { account { organizations { id } } }')['account']['organizations']:
        for c in buffer(key, 'query { channels(input: %s) { id name service } }' % gql(dict(organizationId=o['id'])))['channels']:
            if c['service'].lower() == 'tiktok': return dict(key=key, org=o['id'], channel=c['id'], name=c['name'])
    raise Problem('The key works, but there is no TikTok account in Buffer yet. Connect TikTok there first.')
def b64(s): return base64.b64encode(s.encode()).decode()
def tiktok_post(b, path, post):
    with open(path, 'rb') as f: r = call('POST', 'https://uploads.buffer.com/uploads', data=f, timeout=600, headers={'Authorization': 'Bearer ' + b['key'], 'Tus-Resumable': '1.0.0', 'Content-Type': 'application/offset+octet-stream', 'Upload-Length': str(os.path.getsize(path)), 'Upload-Metadata': f"filename {b64('video.mp4')},organizationId {b64(b['org'])}"})
    j = body(r)
    if r.status_code == 403: raise Problem('That Buffer key may not upload videos. Make a new one with everything ticked under account, posts and assets, then connect TikTok again.')
    if r.status_code != 201 or j.get('status') != 'ready': raise Problem(f"Buffer did not take the video: {j.get('message') or j.get('status') or r.status_code}")
    p = buffer(b['key'], 'mutation { createPost(input: %s) { ... on PostActionSuccess { post { id } } ... on MutationError { message } } }' % gql(dict(channelId=b['channel'], text=words(post, 'tiktok'), schedulingType=Word('automatic'), mode=Word('customScheduled'), needsApproval=False, dueAt=zulu(brain.when(post)), assets=[dict(video=dict(id=j['id']))], metadata=dict(tiktok=dict(isBrandOrganic=True)))))['createPost'] # isBrandOrganic: TikTok wants it said when someone promotes their own thing
    if 'post' not in p: raise Problem('Buffer said: ' + p.get('message', '?'))
    return p['post']['id']
def words(post, where): # under the video
    say = random.Random(post['seed']).choice
    if where == 'tiktok': return f"{post['title'].rstrip('.')}{'' if post['title'][-1] in '?!' else '.'} {say((f'Search {OWNER} on Roblox to find it', f'The game is by {OWNER} on Roblox', f'There are a lot of these, mine is by {OWNER}'))}. {say(('16+ only for now', 'Only for 16+ right now', '16+ for now'))} #roblox #robloxgame #dontmelt"
    return f"{post['title']}\n\n{GAME} on Roblox, by {OWNER}. There are a lot of games with that name, so search for {OWNER} to find this one.\n{LINK}\n\nIt's 16+ only for now. If you are 16+, come play and help open it for everyone.\n\n#roblox #shorts #dontmelt"

# ---------------------------------------------------------------- making a video, in a program of its own: when it is done all its memory is free again
@functools.lru_cache(maxsize=1)
def menu(): return json.loads(subprocess.run([sys.executable, os.path.join(HERE, 'machine', 'ideas.py'), 'menu'], capture_output=True, text=True, check=True).stdout)
def make(job): # job: seed, idea and the look. Gives the file, and adds the title
    path = os.path.join(TMP, f"video-{job['seed']}.mp4"); r = subprocess.run([sys.executable, os.path.join(HERE, 'machine', 'ideas.py'), 'make', path, json.dumps({k: job[k] for k in ('seed', 'idea', *brain.FIELDS) if k in job})], capture_output=True, text=True, timeout=1500)
    if r.returncode: print(r.stderr[-3000:], flush=True); raise Problem('Making the video went wrong.')
    job.setdefault('title', json.loads(r.stdout)['title']); return path

# ---------------------------------------------------------------- the work
doing, _busy = {'now': ''}, threading.Lock()
def ready(s): return [k for k, v in (('youtube', 'google'), ('tiktok', 'buffer')) if v in s]
def numbers(): # views, likes and so on, twice a day
    s = load(); now = utc(); s.setdefault('posts', []); new = {}
    if now.timestamp() - s.get('looked', 0) < 11 * 3600: return
    doing['now'] = 'Looking at the numbers'; mine = [p for p in s['posts'] if 0 < (now - brain.when(p)).total_seconds() < 30 * 86400]; oops = {}
    try:
        ids = {p['youtube']['id']: p['at'] for p in mine if p.get('youtube', {}).get('id')}; l = list(ids)
        if 'google' in s and l:
            h = google_token(s['google'])
            for i in range(0, len(l), 50):
                r = call('GET', 'https://www.googleapis.com/youtube/v3/videos', params=dict(part='statistics,status', id=','.join(l[i:i + 50]), maxResults=50), headers=h)
                if r.status_code != 200: raise Problem(youtube_error(r))
                for v in body(r).get('items', []):
                    t, at = v['statistics'], ids[v['id']]
                    if v['status']['privacyStatus'] == 'private': # its time has come and nobody can see it
                        if now - dt.datetime.fromisoformat(at) > dt.timedelta(hours=1): oops['youtube'] = 'YouTube is keeping some videos private. YouTube Studio says why.'
                        continue
                    new[at, 'youtube'] = dict(views=int(t.get('viewCount', 0)), likes=int(t.get('likeCount', 0)), comments=int(t.get('commentCount', 0)))
    except Problem as e: oops['youtube'] = str(e)
    try:
        ids = {p['tiktok']['id']: p['at'] for p in mine if p.get('tiktok', {}).get('id')}; after = None
        if 'buffer' in s and ids: # Buffer takes 1,000 questions in 30 days, so only the last eight days. After that views hardly change
            ask = gql(dict(organizationId=s['buffer']['org'], filter=dict(status=[Word('sent'), Word('error')], channelIds=[s['buffer']['channel']], dueAt=dict(start=zulu(now - dt.timedelta(days=8)))), sort=[dict(field=Word('dueAt'), direction=Word('desc'))]))
            for _ in range(3):
                q = buffer(s['buffer']['key'], 'query { posts(first: 50, %sinput: %s) { edges { node { id status metrics { type value } } } pageInfo { endCursor hasNextPage } } }' % (f'after: {gql(after)}, ' if after else '', ask))['posts']
                for e in q['edges']:
                    m = {x['type'].lower(): x['value'] or 0 for x in e['node'].get('metrics') or []}
                    if e['node']['id'] in ids and e['node']['status'] == 'error': oops['tiktok'] = 'TikTok did not take some of the videos. Buffer says why.'
                    elif e['node']['id'] in ids and m: new[ids[e['node']['id']], 'tiktok'] = dict(views=int(m.get('views') or m.get('impressions') or 0), likes=int(m.get('likes') or m.get('reactions') or 0), comments=int(m.get('comments', 0)), shares=int(m.get('shares', 0)))
                after = q['pageInfo']['endCursor']
                if not q['pageInfo']['hasNextPage']: break
    except Problem as e: oops['tiktok'] = str(e)
    with state() as s:
        s['looked'] = now.timestamp(); s['number_error'] = oops
        for p in s.get('posts', []):
            for k in ('youtube', 'tiktok'):
                if (p['at'], k) in new: p[k]['stats'] = new[p['at'], k]
def give(post, path): # to every platform that does not have it yet
    s = load()
    for k, f, conf in (('youtube', youtube_post, 'google'), ('tiktok', tiktok_post, 'buffer')):
        if conf not in s or post.get(k, {}).get('id'): continue
        doing['now'] = f"Sending \"{post['title']}\" to {dict(youtube='YouTube', tiktok='TikTok')[k]}"
        try: got = dict(id=f(s[conf], path, post))
        except Problem as e: got = dict(error=str(e), tries=post.get(k, {}).get('tries', 0) + 1)
        post[k] = got
        with state() as t: [p.update({k: got, 'title': post['title']}) for p in t['posts'] if p['at'] == post['at']]
def step(): # one video, or nothing to do
    s = load(); now = utc(); posts = s.get('posts', []); on = ready(s)
    if not on or s.get('paused'): return False
    for p in posts: # try again when a platform said no, as long as there is time
        if (brain.when(p) - now).total_seconds() > 1200 and any(not p.get(k, {}).get('id') and p.get(k, {}).get('tries', 0) < 3 and time.time() - p.get('tried', 0) > 3000 for k in on): post = p; break
    else:
        free = brain.free_slots(posts, now, s.get('per_day', 10))
        if not free: return False
        rng = random.Random(); post = dict(brain.decide(posts, now, free[0], menu(), rng), at=free[0].isoformat(), seed=rng.randrange(1, 10 ** 9)); doing['now'] = 'Making a video'
    path = make(post); post['tried'] = time.time()
    try:
        with state() as t:
            if not any(p['at'] == post['at'] for p in t.setdefault('posts', [])): t['posts'].append(post); t['posts'] = t['posts'][-900:] # about three months
            else: [p.update(tried=post['tried']) for p in t['posts'] if p['at'] == post['at']]
        give(post, path)
    finally: os.remove(path)
    return True
def work():
    if not _busy.acquire(blocking=False): return
    try:
        numbers()
        while step(): pass
        with state() as s: s.pop('error', None)
    except Exception as e:
        traceback.print_exc()
        with state() as s: s['error'] = str(e) if isinstance(e, Problem) else 'Something went wrong. It tries again by itself. The log on Railway says what it was.'
    finally: doing['now'] = ''; _busy.release()
def kick(): threading.Thread(target=work, daemon=True).start()
def test_video(): # one to look at, posted nowhere
    if not _busy.acquire(blocking=False): return
    try: doing['now'] = 'Making a test video'; rng = random.Random(); s = load(); path = make(dict(brain.decide(s.get('posts', []), utc(), utc(), menu(), rng), seed=rng.randrange(1, 10 ** 9))); os.replace(path, os.path.join(TMP, 'test.mp4')); doing['test'] = time.time()
    except Exception as e: traceback.print_exc(); doing['test_error'] = str(e) if isinstance(e, Problem) else 'Making the video went wrong.'
    finally: doing['now'] = ''; _busy.release()
def clock(): # looks every four minutes if something has to be done. Railway's free plan puts a program to sleep after five minutes without a word to the internet, so it says one
    while True:
        kick()
        with contextlib.suppress(Problem): call('GET', 'https://www.google.com/generate_204', timeout=20)
        time.sleep(240)
