import hashlib
import ipaddress
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   send_file, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from poster import make_poster

app = Flask(__name__)
data_dir = Path(os.environ.get('BOX_DATA', app.instance_path))
data_dir.mkdir(mode=0o700, exist_ok=True, parents=True)
key_file = data_dir / 'session.key'
if not key_file.exists():
    try:
        with key_file.open('xb') as file:
            os.chmod(key_file, 0o600)
            file.write(secrets.token_bytes(32))
    except FileExistsError:
        pass
public_origin = os.environ.get('PUBLIC_BASE_URL', '').rstrip('/')
app.config.update(SECRET_KEY=key_file.read_bytes(), MAX_CONTENT_LENGTH=128 * 1024,
                  SESSION_COOKIE_SAMESITE='Lax', SESSION_COOKIE_SECURE=public_origin.startswith('https:'))

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(data_dir / 'box.sqlite3', timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db

@app.teardown_appcontext
def close_db(_error):
    if 'db' in g:
        g.db.close()

with app.app_context():
    db().executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL, recovery_hash TEXT NOT NULL, version INTEGER DEFAULT 1,
        created_at INTEGER DEFAULT (strftime('%s','now')));
    CREATE TABLE IF NOT EXISTS boxes(id INTEGER PRIMARY KEY, token TEXT UNIQUE NOT NULL,
        owner_user_id INTEGER NOT NULL REFERENCES users, title TEXT NOT NULL, intro TEXT NOT NULL,
        is_open INTEGER NOT NULL DEFAULT 1, created_at INTEGER DEFAULT (strftime('%s','now')));
    CREATE TABLE IF NOT EXISTS questions(id INTEGER PRIMARY KEY, box_id INTEGER NOT NULL REFERENCES boxes,
        asker_user_id INTEGER REFERENCES users, asker_local_id TEXT, author TEXT NOT NULL,
        content TEXT NOT NULL, is_deleted INTEGER DEFAULT 0, created_at INTEGER DEFAULT (strftime('%s','now')));
    CREATE TABLE IF NOT EXISTS answers(id INTEGER PRIMARY KEY, question_id INTEGER UNIQUE NOT NULL REFERENCES questions,
        content TEXT NOT NULL, is_public INTEGER NOT NULL, created_at INTEGER DEFAULT (strftime('%s','now')),
        updated_at INTEGER DEFAULT (strftime('%s','now')));
    CREATE INDEX IF NOT EXISTS question_box ON questions(box_id,id);
    CREATE INDEX IF NOT EXISTS question_account ON questions(asker_user_id,created_at);
    CREATE INDEX IF NOT EXISTS question_guest ON questions(asker_local_id,created_at);
    CREATE TABLE IF NOT EXISTS attempts(name TEXT PRIMARY KEY, since INTEGER NOT NULL, count INTEGER NOT NULL);
    ''')

@app.before_request
def identity():
    if request.endpoint == 'static':
        return
    g.user = db().execute('SELECT id,name,version FROM users WHERE id=? AND version=?',
                          (session.get('uid'), session.get('version'))).fetchone()
    if not g.user and 'uid' in session:
        session.clear()
    session.setdefault('csrf', secrets.token_urlsafe(24))
    if not g.user:
        session.setdefault('visitor', secrets.token_hex(32))
    if request.method == 'POST' and not secrets.compare_digest(request.form.get('csrf','').encode(), session['csrf'].encode()):
        abort(400, '页面凭证已过期，请返回并刷新页面后重试。')

@app.after_request
def headers(response):
    if request.endpoint != 'static':
        response.headers['Cache-Control'] = 'private, no-store'
    response.headers['Referrer-Policy'] = 'same-origin'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    return response

@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
@app.errorhandler(429)
def error_page(error):
    message = error.description if error.code != 404 else '找不到这个提问箱或页面。'
    return render_template('message.html', title='暂时无法继续', message=message), error.code

@app.template_filter('stampdate')
def stampdate(ts):
    return datetime.fromtimestamp(ts, timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')

def public_url(box):
    return (public_origin or request.host_url.rstrip('/')) + url_for('share', token=box['token'])

def guest_id():
    return hashlib.sha256(session['visitor'].encode()).hexdigest()

def field(name, limit, required=True):
    value = request.form.get(name, '').strip()
    if (required and not value) or len(value) > limit:
        abort(400, f'请检查输入内容，必填项不能为空，字数上限为 {limit}。')
    return value

def account_session(user):
    if 'visitor' in session:
        db().execute('UPDATE questions SET asker_user_id=?, asker_local_id=NULL WHERE asker_local_id=?',
                     (user['id'], guest_id()))
        db().commit()
    session.clear()
    session.update(uid=user['id'], version=user['version'], csrf=secrets.token_urlsafe(24))

@app.post('/visitor/restore')
def restore():
    value = request.form.get('visitor', '')
    if not g.user and re.fullmatch('[a-f0-9]{64}', value):
        session['visitor'] = value
    return '', 204

@app.route('/')
def home():
    boxes = []
    if g.user:
        boxes = db().execute('''SELECT b.*, (SELECT count(*) FROM questions q LEFT JOIN answers a ON a.question_id=q.id
            WHERE q.box_id=b.id AND NOT q.is_deleted AND a.id IS NULL) pending FROM boxes b
            WHERE owner_user_id=? ORDER BY b.id DESC''', (g.user['id'],)).fetchall()
    return render_template('home.html', boxes=boxes)

@app.route('/register', methods=['GET','POST'], endpoint='register')
@app.route('/login', methods=['GET','POST'], endpoint='login')
@app.route('/reset', methods=['GET','POST'], endpoint='reset')
def auth():
    mode = request.path[1:]
    destination = request.args.get('next', '')
    if not re.fullmatch(r'/s/[A-Za-z0-9_-]+|/preview\.html(?:\?empty)?', destination):
        destination = None
    if request.method == 'GET':
        return render_template('auth.html', mode=mode, destination=destination)
    name = field('name', 24)
    password = request.form.get('password', '')
    if not password or len(password) > 128 or (mode != 'login' and len(password) < 8):
        abort(400, '请使用 8 至 128 位密码。')
    if mode == 'register' and name.startswith('纸上客·'):
        abort(400, '这个前缀留给访客使用，请换一个账号名。')
    user = db().execute('SELECT * FROM users WHERE name=?', (name,)).fetchone()
    if mode != 'register':
        key = hashlib.sha256((mode + name).encode()).hexdigest()
        since = int(time.time()) - 600
        db().execute('DELETE FROM attempts WHERE since < ?', (since,))
        db().execute('''INSERT INTO attempts VALUES(?, ?, 1) ON CONFLICT(name) DO UPDATE SET count=count+1''', (key,int(time.time())))
        db().commit()
        if db().execute('SELECT count FROM attempts WHERE name=?', (key,)).fetchone()[0] > 12:
            abort(429, '尝试次数过多，请十分钟后再试。')
        stored = 'recovery_hash' if mode == 'reset' else 'password_hash'
        value = request.form.get('recovery','').strip().upper() if mode == 'reset' else password
        if not user or not check_password_hash(user[stored], value):
            abort(400, '账号名、密码或恢复码不正确。')
        db().execute('DELETE FROM attempts WHERE name=?', (key,))
        if mode == 'login':
            db().commit()
            account_session(user)
            return redirect(destination or url_for('home'))
    recovery = ''.join(secrets.choice('23456789ABCDEFGHJKLMNPQRSTUVWXYZ') for _ in range(8))
    hashes = tuple(generate_password_hash(x, method='pbkdf2:sha256:1000000') for x in (password, recovery))
    if mode == 'register':
        try:
            db().execute('INSERT INTO users(name,password_hash,recovery_hash) VALUES(?,?,?)', (name,*hashes))
        except sqlite3.IntegrityError:
            abort(409, '这个账号名已被使用。')
    else:
        changed = db().execute('UPDATE users SET password_hash=?,recovery_hash=?,version=version+1 WHERE id=? AND version=?',
                               (*hashes,user['id'],user['version'])).rowcount
        if not changed:
            abort(409, '恢复码已失效。')
    db().commit()
    if mode == 'register':
        account_session(db().execute('SELECT * FROM users WHERE name=?',(name,)).fetchone())
    else:
        session.clear()
    return render_template('recovery.html', recovery=recovery, mode=mode, destination=destination)

@app.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

@app.post('/boxes')
def create_box():
    if not g.user:
        abort(403, '请先登录再创建提问箱。')
    title, intro = field('title', 40), field('intro', 100, False)
    row = db().execute('INSERT INTO boxes(owner_user_id,token,title,intro) VALUES(?,?,?,?)',
                       (g.user['id'],secrets.token_urlsafe(16),title,intro))
    db().commit()
    flash('提问箱已开启，现在可以邀请朋友了。')
    return redirect(url_for('admin', box_id=row.lastrowid))

def find_box(token):
    box = db().execute('SELECT b.*,u.name owner FROM boxes b JOIN users u ON u.id=b.owner_user_id WHERE token=?',(token,)).fetchone()
    return box or abort(404)

def owned(box_id):
    box = db().execute('SELECT * FROM boxes WHERE id=?',(box_id,)).fetchone()
    if not box:
        abort(404)
    if not g.user or box['owner_user_id'] != g.user['id']:
        abort(403,'只有这个提问箱的创建者可以管理它。')
    return box

letters = '''SELECT q.*, a.content answer,a.is_public,a.updated_at,b.title,b.token FROM questions q
             JOIN boxes b ON b.id=q.box_id LEFT JOIN answers a ON a.question_id=q.id '''

@app.route('/s/<token>', methods=['GET','POST'])
def share(token):
    box = find_box(token)
    is_owner = g.user is not None and g.user['id'] == box['owner_user_id']
    if request.method == 'POST':
        if not g.user:
            return redirect(url_for('login', next=url_for('share', token=token)), code=303)
        if is_owner:
            abort(403, '不能给自己的提问箱提问。')
        content = field('content',500)
        uid = g.user['id']
        db().execute('BEGIN IMMEDIATE')
        if not find_box(token)['is_open']:
            abort(409, '箱主已暂停接收提问。')
        count = db().execute('''SELECT count(*) FROM questions WHERE created_at>? AND
                             asker_user_id=?''',(int(time.time())-60,uid)).fetchone()[0]
        if count >= 3:
            abort(429, '一分钟内最多提问三次，请稍后再试。')
        db().execute('INSERT INTO questions(box_id,asker_user_id,author,content) VALUES(?,?,?,?)',
                     (box['id'],uid,g.user['name'],content))
        db().commit()
        flash('已提问，可在「我的提问」查看回答。')
        return redirect(url_for('share',token=token))
    page = max(1,min(request.args.get('page',1,type=int), 10**8))
    condition = ' WHERE q.box_id=? AND NOT q.is_deleted AND a.is_public=1 '
    rows = db().execute(letters + condition + 'ORDER BY a.updated_at DESC,q.id DESC LIMIT 20 OFFSET ?', (box['id'],(page-1)*20)).fetchall()
    total = db().execute('SELECT count(*) FROM questions q JOIN answers a ON a.question_id=q.id' + condition,(box['id'],)).fetchone()[0]
    return render_template('share.html',box=box,is_owner=is_owner,rows=rows,total=total,page=page,now=time.time(),address=public_url(box))

@app.get('/admin/<int:box_id>')
def admin(box_id):
    box = owned(box_id)
    rows = db().execute(letters+'WHERE q.box_id=? AND NOT q.is_deleted ORDER BY q.id DESC',(box_id,)).fetchall()
    stats = [sum(r['is_public']==state for r in rows) for state in (None,1,0)]
    address = public_url(box)
    host = urlsplit(address).hostname
    try:
        ip = ipaddress.ip_address(host)
        network = 'loopback' if ip.is_loopback else ('local' if ip.is_private else 'public')
    except ValueError:
        network = 'loopback' if host == 'localhost' else 'public'
    return render_template('admin.html', box=box, rows=rows, stats=stats, address=address, network=network)

@app.post('/admin/<int:box_id>')
def manage(box_id):
    db().execute('BEGIN IMMEDIATE')
    owned(box_id)
    action = request.form.get('action')
    if action in ('open','close'):
        db().execute('UPDATE boxes SET is_open=? WHERE id=?',(action=='open',box_id))
    else:
        ids = request.form.getlist('id')
        if not ids or not all(v.isascii() and v.isdigit() and len(v)<=18 for v in ids):
            abort(400,'请选中要处理的问题。')
        for qid in set(ids):
            if not db().execute('SELECT id FROM questions WHERE id=? AND box_id=? AND NOT is_deleted',(qid,box_id)).fetchone():
                abort(403,'所选问题不属于这个箱子，或已被删除。')
        if action in ('private-answer','public-answer') and len(ids)==1:
            db().execute('''INSERT INTO answers(question_id,content,is_public) VALUES(?,?,?) ON CONFLICT(question_id)
                DO UPDATE SET content=excluded.content,is_public=excluded.is_public,updated_at=strftime('%s','now')''',
                (ids[0],field('answer',2000),action=='public-answer'))
        elif action in ('publish','hide'):
            for qid in set(ids):
                result = db().execute("UPDATE answers SET is_public=?,updated_at=strftime('%s','now') WHERE question_id=?",(action=='publish',qid))
                if not result.rowcount:
                    abort(400,'请先写下回答，再调整公开状态。本次选择均未更改。')
        elif action == 'delete':
            db().executemany('UPDATE questions SET is_deleted=1 WHERE id=?',[(qid,) for qid in ids])
        else:
            abort(400,'操作无效。')
    db().commit()
    flash('已保存。')
    return redirect(url_for('admin',box_id=box_id))

@app.get('/me')
def me():
    uid = g.user['id'] if g.user else None
    rows = db().execute(letters+'WHERE q.asker_user_id=? OR q.asker_local_id=? ORDER BY q.id DESC',
                        (uid,None if uid else guest_id())).fetchall()
    return render_template('me.html',rows=rows)

@app.get('/share-card/<token>.png')
@app.get('/og/<token>.png')
def poster(token):
    box = find_box(token)
    return send_file(make_poster(box,public_url(box)),mimetype='image/png')

@app.get('/preview.html')
def preview():
    path = url_for('preview') + ('?empty' if 'empty' in request.args else '')
    return render_template('preview.html', login_url=url_for('login', next=path))

if __name__ == '__main__':
    app.run(host=os.environ.get('BIND','127.0.0.1'),port=int(os.environ.get('PORT',8371)),debug=False)
