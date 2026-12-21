# coding: utf-8
"""Two-player room and battle relay hosted inside the owner's phone."""
import binascii
import copy
import json
import math
import os
import socket
import threading
import time
try:
    from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler
    from SocketServer import ThreadingMixIn
except ImportError:
    from http.server import HTTPServer, BaseHTTPRequestHandler
    from socketserver import ThreadingMixIn

from local_offline_assets import HERO_IDS, SKIN_IDS
from local_player_profile import nickname
from local_phone_battle import BattleSync, SyncError

PORT = 27889
STATE_PORT = 27888
CLOCK = getattr(time, 'monotonic', time.time)
PLAYER_SKILLS = frozenset((901, 906, 908, 915, 904, 914, 36001))

RUNE_IDS = frozenset((931014, 932014, 933014, 934014, 935014, 936013, 937014, 938014, 939014, 941013, 942013, 943013, 944013, 945013, 946013, 947014, 948013, 949013, 950013, 951013, 952013, 953013, 953014, 954013, 954014, 955013, 956014, 960010, 960011, 960012, 960020, 960021, 960022, 960030, 960031, 960032, 960040, 960041, 960051, 960061, 960071, 960081, 960091, 960101, 960111))
DEFAULT_RUNES = {'934014': 1, '943013': 1, '949013': 1, '960020': 1, '960091': 1, '960012': 1}
try:
    ROOM_STRINGS = (str, unicode)
except NameError:
    ROOM_STRINGS = (str,)


def secret(size=32):
    return binascii.hexlify(os.urandom(size)).decode('ascii')


class RoomError(ValueError):
    pass


def normalize_runes(value):
    if not isinstance(value, dict) or len(value) != 6:
        raise RoomError(u'请选择完整的六槽应援方案')
    normalized = {}
    kinds = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0}
    for raw_id, count in value.items():
        if type(raw_id) is int:
            ident = raw_id
        elif (isinstance(raw_id, ROOM_STRINGS) and 0 < len(raw_id) <= 16 and
              not any(c not in '0123456789' for c in raw_id)):
            ident = int(raw_id)
        else:
            raise RoomError(u'无效应援编号')
        if ident not in RUNE_IDS or str(ident) in normalized or type(count) is not int or count != 1:
            raise RoomError(u'请选择已开放且不重复的应援')
        normalized[str(ident)] = 1
        kinds[ident % 10] += 1
    if kinds != {0: 1, 1: 1, 2: 1, 3: 2, 4: 1}:
        raise RoomError(u'应援需要一位团长、两位不同副团长及红黄蓝成员各一位')
    return normalized


def identity(value, uid, camp, loadout_sync=False):
    if type(loadout_sync) is not bool:
        raise RoomError(u'无效加载配置能力')
    if not isinstance(value, dict):
        raise RoomError('无效玩家资料')
    pid = value.get('player_id', '')
    if len(pid) != 32 or any(c not in '0123456789abcdef' for c in pid):
        raise RoomError('无效玩家标识')
    hero = value.get('display_hero', 19)
    if type(hero) is not int or hero not in HERO_IDS:
        raise RoomError('无效英雄')
    skins = {}
    raw = value.get('equipped_skins', {})
    if not isinstance(raw, dict) or len(raw) > len(HERO_IDS):
        raise RoomError('无效皮肤列表')
    for h, f in raw.items():
        try:
            h = int(h)
        except (TypeError, ValueError):
            raise RoomError('无效皮肤')
        if type(f) is not int or (h, f) not in SKIN_IDS:
            raise RoomError('无效皮肤')
        skins[h] = f
    return dict(user_id=uid, num_id=int(pid[:7], 16)+10000, player_id=pid,
                nickname=nickname(value.get('nickname')), hero_id=hero,
                fashion_id=skins.get(hero, 0),
                player_skill=value.get('player_skill', 901) if type(value.get('player_skill', 901)) is int and value.get('player_skill', 901) in PLAYER_SKILLS else 901,
                rune_info=normalize_runes(value.get('rune_info', DEFAULT_RUNES)),
                loadout_sync=loadout_sync, selected=False, camp=camp, ready=False, loaded=False), skins


class PhoneRooms(object):
    def __init__(self, role, teams='together', clock=CLOCK, seconds=30, loadout_sync=False):
        if teams not in ('together', 'opponents'):
            raise RoomError('无效队伍设置')
        self.lock = threading.RLock()
        self.clock, self.seconds = clock, seconds
        # The original native room label renders an integer, so avoid losing
        # leading zeroes between the host display and the guest input field.
        self.code = str(1000 + int(secret(4), 16) % 9000)
        host, skins = identity(role, 1, 1, loadout_sync)
        self.room = dict(code=self.code, host=1, teams=teams, phase='waiting', revision=1,
                         native=True, battle_connected=False, players={1: host}, match=None)
        self.rooms = {self.code: self.room}
        self.tokens = {secret(): 1}
        self.host_token = next(iter(self.tokens))
        self.skins = {1: skins}
        self.last_seen = {1: clock()}
        self.peer_addresses = {}
        self.join_nonce = None
        self.guest_token = None
        self.deadline = None
        self.closed = False
        self.sync = BattleSync(self, clock=clock)

    def authorize(self, token):
        with self.lock:
            uid = self.tokens.get(token)
            if not uid or self.closed:
                raise RoomError('房间已关闭或连接已失效')
            return uid

    def view(self):
        value = copy.deepcopy(self.room)
        if value['phase'] == 'selecting':
            value['selection_remaining_ms'] = max(0, int(math.ceil((self.deadline-self.clock())*1000)))
        return value

    def join(self, role, code, nonce, address, loadout_sync=False):
        with self.lock:
            if self.closed or code != self.code:
                raise RoomError('房间码错误或房间已关闭')
            if not isinstance(nonce, type(u'')) or len(nonce) != 32 or any(c not in '0123456789abcdef' for c in nonce):
                raise RoomError('无效加入请求')
            guest, skins = identity(role, 2, 1 if self.room['teams'] == 'together' else 2, loadout_sync)
            if guest['player_id'] == self.room['players'][1]['player_id']:
                raise RoomError('两台设备不能使用同一份玩家标识')
            if 2 in self.room['players']:
                if nonce == self.join_nonce and guest['player_id'] == self.room['players'][2]['player_id']:
                    return dict(session=self.guest_token, user_id=2, room=self.view())
                raise RoomError('房间已满')
            if self.room['phase'] != 'waiting':
                raise RoomError('房间已开始')
            host = self.room['players'][1]
            if guest['camp'] == host['camp'] and guest['hero_id'] == host['hero_id']:
                guest['hero_id'] = next(h for h in (20, 19, 35, 40) if h != host['hero_id'] and h in HERO_IDS)
                guest['fashion_id'] = skins.get(guest['hero_id'], 0)
            self.room['players'][2] = guest
            self.skins[2] = skins
            self.last_seen[2] = self.clock()
            self.peer_addresses[1] = address
            self.join_nonce, self.guest_token = nonce, secret()
            self.tokens[self.guest_token] = 2
            self.room['phase'] = 'selecting'
            self.deadline = self.clock() + self.seconds
            self.room['revision'] += 1
            return dict(session=self.guest_token, user_id=2, room=self.view())

    def state(self, uid):
        with self.lock:
            if self.closed or uid not in self.room['players']:
                raise RoomError('房间不存在或已离开')
            self.last_seen[uid] = self.clock()
            if self.room['phase'] == 'selecting':
                if any(self.clock()-seen > 15 for seen in self.last_seen.values()):
                    self.closed = True
                    raise RoomError('玩家已断开，房间已关闭')
                if self.clock() >= self.deadline:
                    self.begin()
            return self.view()

    def select(self, uid, hero=None, fashion=None, player_skill=None, confirm=False, rune_info=None):
        if type(confirm) is not bool:
            raise RoomError(u'无效选人确认参数')
        if player_skill is not None and (type(player_skill) is not int or player_skill not in PLAYER_SKILLS):
            raise RoomError(u'请选择有效的召唤师技能')
        runes = normalize_runes(rune_info) if rune_info is not None else None
        with self.lock:
            self.state(uid)
            if (self.room['phase'] in ('loading', 'awaiting_adapter') and hero is None and
                    fashion is None and player_skill is not None and not confirm and runes is None):
                return self._loading_skill(uid, player_skill)
            if self.room['phase'] not in ('waiting', 'selecting'):
                raise RoomError(u'加载阶段不能修改选人')
            player = self.room['players'][uid]
            if hero is None:
                hero = player['hero_id']
            if fashion is None:
                fashion = player['fashion_id'] if hero == player['hero_id'] else self.skins[uid].get(hero, 0)
            if player_skill is None:
                player_skill = player.get('player_skill', 901)
            if type(player_skill) is not int or player_skill not in PLAYER_SKILLS or type(confirm) is not bool:
                raise RoomError('请选择有效召唤师技能')
            if type(hero) is not int or hero not in HERO_IDS or type(fashion) is not int:
                raise RoomError('请选择有效英雄')
            if fashion and (hero, fashion) not in SKIN_IDS:
                raise RoomError('皮肤与英雄不匹配')
            player = self.room['players'][uid]
            if any(p['user_id'] != uid and p['camp'] == player['camp'] and p['hero_id'] == hero
                   for p in self.room['players'].values()):
                raise RoomError('同队不能选择相同英雄')
            changed = (player['hero_id'] != hero or player['fashion_id'] != fashion or
                       player.get('player_skill', 901) != player_skill or
                       runes is not None and player.get('rune_info') != runes)
            player.update(hero_id=hero, fashion_id=fashion, player_skill=player_skill)
            if runes is not None:
                player['rune_info'] = runes
            if changed or confirm:
                player['selected'] = confirm
                for member in self.room['players'].values():
                    member['ready'] = False
            self.room['revision'] += 1
            return self.view()

    def _loading_skill(self, uid, skill):
        match = self.room['match']
        me = self.room['players'][uid]
        if not match.get('loadout_sync', False):
            raise RoomError(u'双方更新客户端后才能在加载阶段切换技能')
        if skill == me['player_skill']:
            return self.view()
        if match.get('loadout_locked', False):
            raise RoomError(u'双方已进入战斗，不能修改召唤师技能')
        me['player_skill'] = skill
        for rows in (match['lineup'], match['humans']):
            for player in rows:
                if player['user_id'] == uid:
                    player['player_skill'] = skill
        match['loadout_revision'] = match.get('loadout_revision', 1) + 1
        self.room['revision'] += 1
        return self.view()

    def begin(self):
        lineup = []
        players = list(self.room['players'].values())
        if len(players) != 2:
            raise RoomError('请等待第二名玩家')
        for camp in (1, 2):
            team = [copy.deepcopy(p) for p in players if p['camp'] == camp]
            for hero in (19, 20, 21, 61, 23, 24, 22):
                if len(team) == 5:
                    break
                if hero not in [p['hero_id'] for p in team]:
                    team.append(dict(camp=camp, hero_id=hero, fashion_id=0, nickname='AI%d' % hero, user_id=0))
            for player in team:
                player['id'] = len(lineup)+1
                lineup.append(player)
        self.room['match'] = dict(id=secret(16), seed=int(secret(4), 16) % (2**31), mode=123,
                                  humans=copy.deepcopy(players), required_ai=8, adapter='world-sync-v1',
                                  lineup=lineup, peer_key=secret(), state_port=STATE_PORT,
                                  loadout_revision=1, loadout_locked=False,
                                  loadout_sync=all(p.get('loadout_sync', False) for p in players),
                                  host_peer_ip=self.peer_addresses.get(1, ''))
        self.room['phase'] = 'loading'
        self.room['revision'] += 1

    def leave(self, uid):
        with self.lock:
            if uid == 1:
                self.closed = True
                self.rooms.clear()
            else:
                self.room['players'].pop(uid, None)
                self.last_seen.pop(uid, None)
                self.skins.pop(uid, None)
                self.tokens = dict((key, member) for key, member in self.tokens.items() if member != uid)
                self.room.update(phase='waiting', match=None, revision=self.room['revision']+1)
                self.deadline = self.join_nonce = self.guest_token = None
            return dict(left=True)

    def handle(self, uid, path, body):
        if not isinstance(body, dict):
            raise RoomError('无效请求')
        if path == '/api/battle/exchange':
            return self.sync.exchange(uid, body)
        if path == '/api/rooms/state':
            return self.state(uid)
        if path == '/api/rooms/select':
            return self.select(uid, body.get('hero_id'), body.get('fashion_id'), body.get('player_skill'), body.get('confirm', False), body.get('rune_info'))
        if path == '/api/rooms/leave':
            return self.leave(uid)
        if path == '/api/rooms/loaded':
            with self.lock:
                room = self.state(uid)
                if not room.get('match') or body.get('match_id') != room['match']['id']:
                    raise RoomError('对局已失效')
                self.room['players'][uid]['loaded'] = True
                return self.view()
        raise RoomError('不支持的房间操作')


class RoomHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 8

    def __init__(self, address, core):
        self.core = core
        self.slots = threading.BoundedSemaphore(8)
        self.attempts = {}
        HTTPServer.__init__(self, address, RoomHandler)

    def process_request(self, request, client_address):
        if not self.slots.acquire(False):
            self.shutdown_request(request)
            return
        try:
            ThreadingMixIn.process_request(self, request, client_address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            ThreadingMixIn.process_request_thread(self, request, client_address)
        finally:
            self.slots.release()


class RoomHandler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def setup(self):
        BaseHTTPRequestHandler.setup(self)
        self.connection.settimeout(5)
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    def log_message(self, *args):
        pass

    def reply(self, status, value):
        body = json.dumps(value, separators=(',', ':')).encode('utf8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.process(False)

    def do_POST(self):
        self.process(True)

    def process(self, has_body):
        try:
            count = int(self.headers.get('Content-Length', '0'))
            if not 0 <= count <= 2097152 or self.headers.get('Transfer-Encoding'):
                self.close_connection = True
                return self.reply(413, dict(error=u'请求过大'))
            if not has_body and count:
                self.close_connection = True
                return self.reply(400, dict(error=u'无效请求'))
            body = json.loads(self.rfile.read(count)) if count else {}
            if self.path == '/lan/join' and has_body:
                if not isinstance(body, dict):
                    raise RoomError('无效请求')
                with self.server.core.lock:
                    now = CLOCK()
                    self.server.attempts = dict((ip, [t for t in rows if now-t < 60])
                                               for ip, rows in self.server.attempts.items() if any(now-t < 60 for t in rows))
                    attempts = self.server.attempts.setdefault(self.client_address[0], [])
                    if len(attempts) >= 10 or len(self.server.attempts) > 64:
                        return self.reply(429, dict(error=u'尝试过于频繁，请稍后重试'))
                    attempts.append(now)
                result = self.server.core.join(body.get('profile'), body.get('code'), body.get('nonce'), self.client_address[0], body.get('loadout_sync', False))
            else:
                cookies = dict(part.strip().split('=', 1) for part in self.headers.get('Cookie', '').split(';') if '=' in part)
                try:
                    uid = self.server.core.authorize(cookies.get('local_session'))
                except RoomError:
                    return self.reply(401, dict(error=u'房间已关闭或连接已失效'))
                result = self.server.core.handle(uid, self.path, body)
            return self.reply(200, result)
        except (RoomError, SyncError) as error:
            self.close_connection = True
            value = error.args[0] if error.args else u'无效请求'
            if isinstance(value, bytes):
                value = value.decode('utf8', 'replace')
            return self.reply(409, dict(error=value))
        except (ValueError, TypeError, KeyError) as error:
            self.close_connection = True
            value = error.args[0] if error.args else u'无效请求'
            if isinstance(value, bytes):
                value = value.decode('utf8', 'replace')
            if not isinstance(value, type(u'')):
                value = u'无效请求'
            return self.reply(400, dict(error=value))
        except (IOError, OSError):
            self.close_connection = True


class Service(object):
    def __init__(self, role, teams='together', address=('', PORT), loadout_sync=False):
        raise RuntimeError('PHONE_HOSTING_DISABLED')
        self.core = PhoneRooms(role, teams, loadout_sync=loadout_sync)
        self.server = RoomHTTPServer(address, self.core)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.daemon = True
        self.thread.start()

    def close(self):
        self.core.leave(1)
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)
