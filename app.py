# The page: choose a password, connect YouTube and TikTok, see what is planned and what people like. robot.py does the work.
import os, secrets, threading, time, datetime as dt
from flask import Flask, abort, jsonify, redirect, render_template, request, send_file, session
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash
import brain, robot
app = Flask(__name__); app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)
with robot.state() as s: app.secret_key = s.setdefault('cookie', secrets.token_hex(32))
app.config.update(SESSION_COOKIE_SECURE=bool(os.environ.get('RAILWAY_ENVIRONMENT')), SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_HTTPONLY=True, PERMANENT_SESSION_LIFETIME=dt.timedelta(days=60), MAX_CONTENT_LENGTH=100_000)
if not os.environ.get('NO_WORK'): threading.Thread(target=robot.clock, daemon=True).start()
wrong = [] # when a wrong password was typed

IDEA = dict(melt='Last one to melt', race='Race to the shade', guess='Guess the skin', odd='Odd one out', cups='Follow the crystal', pause='Pause to get yours', roll='Cracking ice', pick='Left or right', types='Types of players', top='Top 5')
PLACE = {'youtube': 'YouTube', 'tiktok': 'TikTok'}
@app.template_filter('time')
def time_(iso): t = dt.datetime.fromisoformat(iso).astimezone(brain.ZONE); d = (t.date() - robot.utc().astimezone(brain.ZONE).date()).days; return {0: 'Today', 1: 'Tomorrow', -1: 'Yesterday'}.get(d, t.strftime('%b %-d')) + t.strftime(', %-I:%M %p')
@app.template_filter('short')
def short(n): return f'{n / 1e6:.1f}M' if n >= 1e6 else f'{n / 1e3:.1f}K' if n >= 1e4 else f'{n:,}'

def key(s): return [robot.doing.get('test'), robot.doing.get('test_error'), 'google' in s, 'google_wait' in s, s.get('google_error'), s.get('error'), len(s.get('posts', [])), sum('id' in p.get(k, {}) for p in s.get('posts', []) for k in PLACE)] # when this changes, the page shows itself again
def view():
    s = robot.load(); now = robot.utc(); posts = sorted(s.get('posts', []), key=brain.when); score = brain.scores(posts, now); likes = []
    for i, name in IDEA.items():
        row = {k: brain.taste(posts, score, 'idea', k).get(i) for k in PLACE}; both = brain.taste(posts, score, 'idea').get(i)
        if both: likes.append(dict(name=name, all=both[0], n=both[1], **{k: row[k] and dict(x=2 ** row[k][0], wide=min(100, round(38 * 2 ** row[k][0])), way='up' if row[k][0] > .07 else 'down' if row[k][0] < -.07 else '') for k in PLACE}))
    mine = [p for p in posts if brain.when(p) <= now]
    return dict(key=key(s), s=s, names=IDEA, places=PLACE, on=robot.ready(s), next=[p for p in posts if brain.when(p) > now], past=mine[::-1][:30], likes=sorted(likes, key=lambda r: -r['all']), wait=s.get('google_wait'), doing=robot.doing, disk=os.path.ismount(robot.DATA) or not os.environ.get('RAILWAY_ENVIRONMENT'), total={k: sum(p.get(k, {}).get('stats', {}).get('views', 0) for p in mine) for k in PLACE})
def inside(): p = robot.load().get('password'); return bool(p) and session.get('in') == p

@app.get('/')
def home():
    s = robot.load()
    if 'password' not in s: return render_template('door.html', new=True)
    if not inside(): return render_template('door.html', new=False)
    return render_template('page.html', **view())
@app.get('/privacy') # Google asks for this page before it lets the app go live
def privacy(): return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Privacy policy</title><link rel="stylesheet" href="/static/style.css"><main><h1>Privacy policy</h1><section class="card">
<p>Video robot is a private tool. Only its owner uses it, to post videos about the Roblox game Don't Melt! to the owner's own YouTube channel and TikTok account.</p>
<p><b>What it uses.</b> With the owner's permission it uses YouTube API Services to upload videos to the owner's channel and to read the channel's name and those videos' views, likes and comment counts.</p>
<p><b>What it keeps.</b> The sign-in given by Google, the channel's name, and the list of posted videos with their numbers. They are stored on the robot's own server, hosted by Railway, and used only to post videos and decide what to make next.</p>
<p><b>Who gets it.</b> Nobody. It is not sold, shared or used for ads. It collects nothing about visitors or viewers. One cookie keeps the owner logged in.</p>
<p><b>Removing it.</b> Disconnect YouTube on the robot's page deletes the sign-in. Access can also be removed at <a href="https://myaccount.google.com/permissions">Google's permissions page</a>. Deleting the server's storage deletes everything.</p>
<p>See also the <a href="https://policies.google.com/privacy">Google Privacy Policy</a> and the <a href="https://www.youtube.com/t/terms">YouTube Terms of Service</a>. Questions go to the support email shown on the Google sign-in screen.</p></section></main></html>"""
@app.get('/status')
def status():
    if not inside(): abort(403)
    try: robot.google_wait()
    except robot.Problem: pass
    return jsonify(now=robot.doing['now'], key=key(robot.load()))
@app.get('/test.mp4')
def test_mp4(): f = os.path.join(robot.TMP, 'test.mp4'); return send_file(f, conditional=True, max_age=0) if inside() and os.path.exists(f) else abort(404)
@app.post('/')
def change():
    f, what, s = request.form, request.form.get('do'), robot.load(); problem = None
    if what == 'password' and 'password' not in s:
        if len(f['password']) < 8: return render_template('door.html', new=True, problem='Use at least 8 letters or numbers.')
        with robot.state() as s: s['password'] = generate_password_hash(f['password']); session['in'] = s['password']; session.permanent = True
        return redirect('/')
    if what == 'login' and 'password' in s:
        wrong[:] = [t for t in wrong if time.time() - t < 600]
        if len(wrong) >= 10: return render_template('door.html', new=False, problem='Too many wrong passwords. Wait ten minutes.'), 429
        if check_password_hash(s['password'], f.get('password', '')): session['in'] = s['password']; session.permanent = True; return redirect('/')
        wrong.append(time.time()); return render_template('door.html', new=False, problem='That is not the password.'), 403
    if not inside(): return redirect('/')
    try:
        if what == 'google': w = robot.google_start(f['id'].strip(), f['secret'].strip())
        if what == 'buffer': b = robot.buffer_start(f['key'].strip())
    except robot.Problem as e: problem = str(e)
    with robot.state() as s:
        if what in ('google', 'buffer'): s.pop(what + '_error', None)
        if problem: s[what + '_error'] = problem
        elif what == 'google': s['google_wait'] = w
        elif what == 'buffer': s['buffer'] = b
        elif what == 'stop': s.pop('google_wait', None)
        elif what == 'forget' and f['which'] in ('google', 'buffer'): s.pop(f['which'], None)
        elif what == 'pause': s['paused'] = not s.get('paused')
        elif what == 'many': s['per_day'] = min(10, max(1, int(f['many'] or 10)))
    if what == 'out': session.clear()
    if what == 'test' and not robot.doing['now']: robot.doing.pop('test_error', None); threading.Thread(target=robot.test_video, daemon=True).start(); time.sleep(.2)
    elif not problem and what in ('buffer', 'pause', 'many'): robot.kick()
    return redirect('/' + {'google': '#youtube', 'buffer': '#tiktok', 'test': '#test'}.get(what, ''))
