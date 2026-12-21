"""Local account test harness. Does not implement the NeoX game wire protocol."""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
import ipaddress
import threading
from contextlib import contextmanager
from pathlib import Path

from flask import Flask, jsonify, request, make_response
from werkzeug.serving import make_server
from game_store import GameStore, CATALOG
import game_launch
from network_config import load_network
from rooms import Rooms, RoomError
from battle_sync import BattleSync, SyncError
from battle_http import BattleRequestHandler

ROOT = Path(__file__).resolve().parent


def create_app(db_path=None, network=None):
    app = Flask(__name__)
    from resource_downloads import register_resources
    register_resources(app)
    from client_updates import register_client_updates
    register_client_updates(app, root=ROOT/'published')
    network = network or dict(allowed_hosts={'127.0.0.1', 'localhost'}, advertised_host='127.0.0.1')
    app.config['MAX_CONTENT_LENGTH'] = 8192
    database = Path(db_path or ROOT / 'data' / 'accounts.sqlite3')
    database.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect():
        db = sqlite3.connect(database, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    with connect() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS accounts (
          id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
          salt TEXT NOT NULL, password_hash TEXT NOT NULL, created INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions (
          digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS profiles (
          user_id INTEGER PRIMARY KEY, nickname TEXT NOT NULL);
        ''')
    game_store = GameStore(database)
    rooms = Rooms()
    app.extensions['local_rooms'] = rooms
    battle_sync = BattleSync(rooms)
    app.extensions['battle_sync'] = battle_sync
    # P2P/RTC implementations remain on disk, but are never initialized.

    def password_hash(password, salt):
        return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt),
                              n=16384, r=8, p=1).hex()

    def current_user():
        token = request.cookies.get('local_session', '')
        digest = hashlib.sha256(token.encode()).hexdigest()
        with connect() as db:
            return db.execute('''SELECT a.id,a.username,p.nickname FROM sessions s
                JOIN accounts a ON a.id=s.user_id JOIN profiles p ON p.user_id=a.id
                WHERE s.digest=? AND s.expires>?''', (digest, int(time.time()))).fetchone()

    @app.before_request
    def restrict_requests():
        if request.path == '/api/battle/exchange':
            request.max_content_length = 1572864
        elif request.path == '/api/battle/rtc':
            request.max_content_length = 65536
        # Keep a host allowlist and same-origin checks when serving the LAN.
        if request.host.split(':')[0].lower() not in network['allowed_hosts']:
            return jsonify(error='invalid_host'), 403
        if request.method == 'POST':
            origin = request.headers.get('Origin')
            if origin and origin != request.host_url.rstrip('/'):
                return jsonify(error='invalid_origin'), 403
            if not request.is_json:
                return jsonify(error='json_required'), 415
            if not isinstance(request.get_json(silent=True), dict):
                return jsonify(error='invalid_json'), 400

    @app.after_request
    def headers(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        return response

    @app.get('/')
    def index():
        return (ROOT / 'index.html').read_text(encoding='utf-8')

    @app.get('/rooms')
    def rooms_page():
        return (ROOT / 'rooms.html').read_text(encoding='utf-8')

    @app.post('/api/battle/exchange')
    def battle_exchange():
        user = current_user()
        if not user:
            return jsonify(error='请先登录'), 401
        try:
            return jsonify(battle_sync.exchange(user['id'], request.get_json()))
        except (RoomError, SyncError) as error:
            return jsonify(error=str(error)), 409

    @app.post('/api/battle/peer')
    @app.post('/api/battle/rtc')
    def disabled_peer_transport():
        if not current_user():
            return jsonify(error='authentication required'), 401
        return jsonify(error='P2P_DISABLED', message='P2P 与 RTC 联机已停用，请使用服务器连接'), 410

    @app.get('/health')
    def health():
        return jsonify(status='ok', game_protocol_connected=game_store.connected(),
                       client_version='4.3.100', service='local-account-test',
                       local_game_auth=True, asset_storage='sqlite', server_direct_rooms=True)

    @app.get('/api/game/profile')
    def game_profile():
        user=current_user()
        if not user:
            return jsonify(error='请先登录'),401
        return jsonify(role=game_store.role(user['id']),catalog=CATALOG)

    @app.route('/api/rooms/<action>', methods=['GET', 'POST'])
    def room_action(action):
        user = current_user()
        if not user:
            return jsonify(error='请先登录'), 401
        if (request.method == 'GET') != (action == 'state'):
            return jsonify(error='invalid_method'), 405
        body = request.get_json() if request.method == 'POST' else {}
        try:
            role = game_store.role(user['id'])
            if action == 'create':
                result = rooms.create(role, body.get('teams', 'opponents'), body.get('native', False), body.get('transport', 'auto'), body.get('loadout_sync', False))
            elif action == 'join':
                result = rooms.join(role, body.get('code'), body.get('loadout_sync', False))
            elif action == 'state':
                result = rooms.state(user['id'])
            elif action == 'select':
                result = rooms.select(role, body.get('hero_id'), body.get('fashion_id'),
                                      body.get('player_skill'), body.get('confirm', False), body.get('rune_info'))
                if body.get('player_skill') is not None:
                    # Persist only after room ownership, phase and skill
                    # validation succeed; failed or foreign requests cannot
                    # change another account's preferred skill.
                    game_store.save_player_skill(user['id'], result['players'][user['id']]['player_skill'])
            elif action == 'lane':
                result = rooms.lane(user['id'], body.get('lane'), body.get('revision'))
            elif action == 'lane_swap':
                result = rooms.swap_lane(user['id'], body.get('operation'), body.get('revision'), body.get('target'), body.get('swap_id'))
            elif action == 'ready':
                result = rooms.ready(user['id'], body.get('ready'), body.get('revision'))
            elif action == 'start':
                result = rooms.start(user['id'], body.get('revision'))
            elif action == 'loaded':
                result = rooms.loaded(user['id'], body.get('match_id'))
            elif action == 'leave':
                result = rooms.leave(user['id'])
            else:
                return jsonify(error='unknown_action'), 404
            return jsonify(result)
        except RoomError as exc:
            return jsonify(error=str(exc)), 409

    @app.post('/api/game/heroes')
    def game_heroes():
        user=current_user()
        if not user:
            return jsonify(error='请先登录'),401
        body=request.get_json()
        try:
            game_store.save_heroes(user['id'],body.get('heroes'),body.get('display_hero'))
        except ValueError as exc:
            return jsonify(error=str(exc)),400
        return jsonify(saved=True,apply_on_next_login=True)

    @app.post('/api/game/ticket')
    def game_ticket():
        user=current_user()
        if not user:
            return jsonify(error='请先登录'),401
        return jsonify(ticket=game_store.issue_ticket(user['id'],request.cookies['local_session']),expires_in=120)

    @app.post('/api/game/launch')
    def game_launch_route():
        try:
            local_peer = ipaddress.ip_address(request.remote_addr or '').is_loopback
        except ValueError:
            local_peer = False
        if (not local_peer or request.host.split(':')[0] not in ('127.0.0.1', 'localhost')
                or request.headers.get('Forwarded') or request.headers.get('X-Forwarded-For')):
            return jsonify(error='启动模拟器仅限服务器本机操作'),403
        user=current_user()
        if not user:
            return jsonify(error='请先登录'),401
        ticket=game_store.issue_ticket(user['id'],request.cookies['local_session'])
        try:
            game_launch.launch(ticket)
        except Exception:
            app.logger.warning('Local emulator launch failed')
            return jsonify(error='启动失败，请确认 MuMu-1 和本地网关已开启'),503
        return jsonify(started=True,role=game_store.role(user['id']))

    @app.post('/api/register')
    def register():
        body = request.get_json()
        username, password = body.get('username'), body.get('password')
        if not isinstance(username, str) or not re.fullmatch(r'[A-Za-z0-9_]{3,32}', username):
            return jsonify(error='用户名需为 3–32 位字母、数字或下划线'), 400
        if not isinstance(password, str) or not 8 <= len(password) <= 128:
            return jsonify(error='密码需为 8–128 位'), 400
        salt = secrets.token_hex(16)
        hashed = password_hash(password, salt)
        try:
            with connect() as db:
                cur = db.execute('INSERT INTO accounts(username,salt,password_hash,created) VALUES(?,?,?,?)',
                                 (username, salt, hashed, int(time.time())))
                db.execute('INSERT INTO profiles(user_id,nickname) VALUES(?,?)', (cur.lastrowid, username))
        except sqlite3.IntegrityError:
            return jsonify(error='用户名已存在'), 409
        return jsonify(registered=True), 201

    @app.post('/api/login')
    def login():
        body = request.get_json()
        username, password = body.get('username'), body.get('password')
        if not isinstance(username, str) or not isinstance(password, str) or len(password) > 128:
            return jsonify(error='用户名或密码错误'), 401
        with connect() as db:
            user = db.execute('SELECT * FROM accounts WHERE username=?', (username,)).fetchone()
        salt = user['salt'] if user else '00' * 16
        actual = password_hash(password, salt)
        if not user or not hmac.compare_digest(actual, user['password_hash']):
            return jsonify(error='用户名或密码错误'), 401
        token = secrets.token_urlsafe(32)
        with connect() as db:
            db.execute('DELETE FROM sessions WHERE expires<=?', (int(time.time()),))
            old = request.cookies.get('local_session', '')
            db.execute('DELETE FROM sessions WHERE digest=?', (hashlib.sha256(old.encode()).hexdigest(),))
            db.execute('INSERT INTO sessions VALUES(?,?,?)',
                       (hashlib.sha256(token.encode()).hexdigest(), user['id'], int(time.time()) + 86400))
        response = make_response(jsonify(logged_in=True))
        response.set_cookie('local_session', token, httponly=True, samesite='Strict', max_age=86400)
        return response

    @app.get('/api/me')
    def me():
        user = current_user()
        return (jsonify(dict(user)) if user else (jsonify(error='请先登录'), 401))

    @app.post('/api/profile')
    def profile():
        user = current_user()
        if not user:
            return jsonify(error='请先登录'), 401
        nickname = request.get_json().get('nickname')
        if not isinstance(nickname, str) or not 1 <= len(nickname.strip()) <= 24:
            return jsonify(error='昵称需为 1–24 位'), 400
        with connect() as db:
            db.execute('UPDATE profiles SET nickname=? WHERE user_id=?', (nickname.strip(), user['id']))
        return jsonify(saved=True)

    @app.post('/api/logout')
    def logout():
        token = request.cookies.get('local_session', '')
        with connect() as db:
            db.execute('DELETE FROM sessions WHERE digest=?', (hashlib.sha256(token.encode()).hexdigest(),))
        response = make_response(jsonify(logged_out=True))
        response.delete_cookie('local_session')
        return response

    @app.get('/api/servers')
    def servers():
        if not current_user():
            return jsonify(error='请先登录'), 401
        return jsonify(servers=[dict(id=1,name='本地大厅',host=network['advertised_host'],port=18766)],
                       capabilities=['account_binding','hero_assets','lobby'],battle_available=False)

    return app


if __name__ == '__main__':
    from authority_service import main
    main()
