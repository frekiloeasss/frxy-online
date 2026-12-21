# coding: utf-8
"""Phone room UI adapter and local/VPN battle transport for the frozen R12 UI."""
import json
import os
import socket
import threading
import time

import local_room_ui as widgets
import local_native_rooms as native
import local_virtual_network as network
import local_peer_transport as peer_base
import local_battle_sync as battle
from local_offline_gateway import ASSETS
from local_offline_catalog import HEROES
from local_phone_rooms import Service, PORT, STATE_PORT, secret

HOST = None
PATH = '/data/data/com.netease.frxy/files/local_network/phone_lan.json'
ENABLED = False


def message(error):
    value = error.args[0] if error.args else u'连接失败'
    if isinstance(value, bytes):
        value = value.decode('utf8', 'replace')
    return value if isinstance(value, type(u'')) else u'连接失败，请检查蒲公英连接和房主地址'


def address():
    try:
        with open(PATH, 'rb') as stream:
            return network.validate_ip(json.loads(stream.read(2048))['host_ip'])
    except (IOError, OSError, ValueError, TypeError, KeyError):
        return ''


def save_address(ip):
    ip = network.validate_ip(ip)
    folder = os.path.dirname(PATH)
    if not os.path.isdir(folder):
        os.makedirs(folder, 0o700)
    descriptor = os.open(PATH+'.tmp', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'wb') as stream:
        stream.write(json.dumps(dict(host_ip=ip)).encode('ascii'))
        stream.flush()
        os.fsync(stream.fileno())
    os.rename(PATH+'.tmp', PATH)
    return ip


def http(ip, path, body, token=''):
    try:
        from httplib import HTTPConnection
    except ImportError:
        from http.client import HTTPConnection
    connection = HTTPConnection(ip, PORT, timeout=3)
    try:
        connection.connect()
        connection.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        payload = json.dumps(body, separators=(',', ':')).encode('utf8')
        connection.request('POST', path, payload, {'Content-Type': 'application/json',
            'Cookie': 'local_session='+token})
        response = connection.getresponse()
        raw = response.read(2097153)
        if len(raw) > 2097152:
            raise ValueError(u'房主返回数据过大')
        value = json.loads(raw)
        if response.status != 200:
            raise ValueError(value.get('error', u'连接失败'))
        return value
    finally:
        connection.close()


def local_selection_skill_ids():
    return frozenset((901, 906, 908, 915, 904, 914, 36001))


def request(ui, path, body=None, action='state'):
    if ui.busy:
        return
    ui.busy = True
    body = dict(body or {})
    if action == 'select' and body.get('hero_id') is not None:
        body.setdefault('fashion_id', ASSETS.role()['equipped_skins'].get(body['hero_id'], 0))
        ui.phone_last_skin = (body.get('hero_id'), body['fashion_id'])
    if action in ('create', 'join'):
        body['loadout_sync'] = True
    role = ASSETS.role() if action in ('profile', 'create', 'join') else None
    if role is not None:
        import moba
        import local_loadout
        saved = ASSETS.ensure().get('offline_assets', {})
        skill = saved.get('player_skill', getattr(moba.avatar, 'player_skill_id', 901))
        role['player_skill'] = skill if type(skill) is int and skill in local_selection_skill_ids() else 901
        role['rune_info'] = local_loadout.selection_runes(role['display_hero'])
    def worker():
        global HOST
        try:
            if action == 'profile':
                value = dict(role=role, catalog=HEROES)
            elif action == 'create':
                if HOST:
                    HOST.close()
                HOST = Service(role, 'together', loadout_sync=body['loadout_sync'])
                ui.auth.update(user_id=1, url='http://127.0.0.1:%d' % PORT,
                               session=HOST.core.host_token, phone_host=True, host_ip='127.0.0.1')
                value = HOST.core.state(1)
                print('[PHONE_LAN_HOST] room='+value['code'])
            elif action == 'join':
                ip = network.validate_ip(body.get('host_ip') or address())
                code = body.get('code', '').strip()
                if len(code) != 4 or not code.isdigit():
                    raise ValueError(u'请输入四位房间码')
                attempt = (ip, code, role['player_id'])
                if getattr(ui, 'phone_join_attempt', None) != attempt:
                    ui.phone_join_attempt, ui.phone_join_nonce = attempt, secret(16)
                joined = http(ip, '/lan/join', dict(profile=role, code=code, nonce=ui.phone_join_nonce, loadout_sync=body['loadout_sync']))
                save_address(ip)
                ui.auth.update(user_id=2, url='http://%s:%d' % (ip, PORT),
                               session=joined['session'], phone_host=False, host_ip=ip)
                value = joined['room']
                print('[PHONE_LAN_JOINED] room='+value['code'])
            elif not ui.auth.get('session'):
                raise ValueError(u'房间不存在，请创建或加入房间')
            elif ui.auth.get('phone_host'):
                if not HOST:
                    raise ValueError(u'房间不存在')
                value = HOST.core.handle(1, path, body)
                if action == 'leave':
                    HOST.close()
                    HOST = None
            else:
                value = http(ui.auth['host_ip'], path, body, ui.auth['session'])
            if action == 'select' and body.get('player_skill') is not None:
                members = value['players']
                accepted = members.get(ui.auth['user_id'], members.get(str(ui.auth['user_id'])))['player_skill']
                ASSETS.update(player_skill=accepted)
            if action == 'leave':
                ui.auth.update(session='', phone_host=False)
                ui.phone_join_attempt = None
            ui.phone_failures = 0
            ui.results.append((action, True, value))
        except Exception as error:
            notice = message(error)
            if action == 'state':
                ui.phone_failures = getattr(ui, 'phone_failures', 0)+1
                if ui.phone_failures >= 3 or u'失效' in notice or u'关闭' in notice:
                    notice = u'房间不存在或已断开，请重新加入'
            ui.results.append((action, False, notice))
    thread = threading.Thread(target=worker)
    thread.daemon = True
    thread.start()


def open_dialog(settings):
    import moba
    settings.close()
    ui = native.ACTIVE
    if ui and ui.room:
        moba.show_tip(widgets.text(u'已在房间中，可在房间界面退出'), 3)
        return
    box = widgets.panel(settings.canvas, 300, 145, 1320, 790, (22, 31, 47))
    box.setLocalZOrder(30)
    settings.dialog = box
    widgets.label(box, u'局域网 / 蒲公英联机', 660, 710, 42)
    widgets.label(box, u'房主创建房间，朋友输入房主手机 IP 和房间码加入', 660, 640, 27)
    widgets.button(box, u'本机创建房间', 390, 520, 540,
                   lambda: perform('create', {}, settings))
    ip = widgets.field(box, u'房主手机的局域网或蒲公英 IP', 160, 390, 1000)
    ip.setString(widgets.text(address()))
    code = widgets.field(box, u'四位房间码', 160, 280, 430)
    widgets.button(box, u'加入房间', 690, 280, 470,
                   lambda: perform('join', dict(host_ip=ip.getString(), code=code.getString()), settings))
    widgets.label(box, u'加入后自动进入选人；30 秒倒计时结束开局', 660, 200, 28)
    widgets.label(box, u'两人同队打人机；昵称、英雄和皮肤读取手机存档', 660, 150, 26)
    widgets.button(box, u'关闭', 490, 45, 340, settings.close)


def perform(action, body, settings=None):
    import moba
    ui = native.ACTIVE
    if not ui or ui.busy:
        moba.show_tip(widgets.text(u'正在准备，请稍后再试'), 2)
        return
    if action == 'join':
        try:
            body['host_ip'] = save_address(body.get('host_ip') or address())
        except (ValueError, IOError, OSError):
            moba.show_tip(widgets.text(u'请输入正确的房主局域网或蒲公英 IPv4 地址'), 4)
            return
    if settings:
        settings.close()
    ui.action(action, body)


class LanPeer(peer_base.UDPPeer):
    def open_socket(self, config):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(('', STATE_PORT))
            return sock
        except Exception:
            sock.close()
            raise

    def accepts(self, target):
        return tuple(target) == (self.config['phone_peer_ip'], STATE_PORT)

    def discover(self):
        with self.lock:
            self.targets = [(self.config['phone_peer_ip'], STATE_PORT)]
            self.frames = peer_base.Frames((self.config['peer_key']+self.config['match_id']).encode('ascii'), self.remote)
            self.metrics.update(manual=True, peer_candidates=1)
        while self.running:
            self.send(dict(kind='probe'))
            for _ in range(10):
                if not self.running:
                    return
                time.sleep(.1)


PlainConnection = next(cls for cls in battle.BattleConnection.__mro__ if cls.__name__ == 'BattleConnection')


class PhoneConnection(PlainConnection):
    def __init__(self, config):
        raise RuntimeError('PHONE_HOSTING_DISABLED')
        PlainConnection.__init__(self, config)
        self.config = config
        self.core = HOST.core if config['user_id'] == config['host'] and HOST else None
        self.peer = None

    def exchange(self, payload):
        if self.peer is None or not self.peer.running:
            try:
                self.peer = LanPeer(self.config)
            except socket.error:
                self.peer = network.UnavailablePeer(self.config)
        peer = self.peer
        data = dict(payload)
        frame = data.get('snapshot')
        if frame:
            peer.publish(frame)
            if peer.healthy():
                del data['snapshot']
            else:
                peer.metrics['relay_frames'] += 1
        if self.core:
            result, sent, received = self.core.sync.exchange(1, data), 0, 0
        else:
            result, sent, received = PlainConnection.exchange(self, data)
        if not peer.host and peer.healthy() and result.get('status') != 'aborted':
            direct, relayed = peer.snapshot, result.get('snapshot')
            if direct and (not relayed or direct['tick'] > relayed['tick']):
                result['snapshot'] = direct
        peer.metrics['route'] = 'phone-udp' if peer.healthy() else 'phone-http'
        return result, sent, received

    def close(self):
        PlainConnection.close(self)
        if self.peer:
            self.peer.close()


def enable():
    raise RuntimeError('PHONE_HOSTING_DISABLED')
    global ENABLED
    if ENABLED:
        return
    ENABLED = True
    native.NativeRooms.request = request
    old_action = native.NativeRooms.action
    def action(ui, name, body=None):
        if name == 'join' and not address() and not (body or {}).get('host_ip'):
            return network.UI.open()
        if name == 'start':
            return
        return old_action(ui, name, body)
    native.NativeRooms.action = action
    # NativeRooms now submits the actual picker hero, skin and skill together.
    native.enable()
    network.SettingsUI.open = open_dialog
    battle.BattleConnection = PhoneConnection
    old_prepare = battle.HeroSync.prepare
    def prepare(sync, avatar):
        old_prepare(sync, avatar)
        for aid, entry_id in sync.avatar_ids.items():
            entry = next(p for p in sync.config['lineup'] if p['id'] == entry_id)
            sync.moba.battle_infos['playerinfos'][aid]['fashion_id'] = entry.get('fashion_id', 0)
        cls = type(avatar)
        original_ai = cls.get_left_ai_hero_info
        def ai_info(owner):
            result = original_ai(owner)
            infos = result[2]
            for entry in sync.config['lineup']:
                info = infos.get(entry['camp'], {}).get(entry['hero_id'])
                if info is not None:
                    info[3] = entry.get('fashion_id', 0)
            return result
        sync.restore.append((cls, 'get_left_ai_hero_info', original_ai))
        cls.get_left_ai_hero_info = ai_info
    battle.HeroSync.prepare = prepare
    old_launch = battle.launch
    def launch(config):
        ui = native.ACTIVE
        match = ui.room['match']
        config.update(phone_lan=True, peer_key=match['peer_key'], seed=match['seed'],
                      phone_peer_ip=match['host_peer_ip'] if ui.auth.get('phone_host') else ui.auth['host_ip'])
        return old_launch(config)
    battle.launch = launch
    old_label = battle.HeroSync.update_network_label
    def label(sync):
        old_label(sync)
        node = getattr(sync, 'network_label', None)
        if node and sync.connected:
            route = u'局域网状态直连' if sync.network.get('route') == 'phone-udp' else u'房主手机同步'
            node.setString(widgets.text(route+u' | %.0fms' % sync.network.get('rtt_ms', 0)))
    battle.HeroSync.update_network_label = label
    import local_world_sync as world
    old_status = world.WorldSync.write_status
    def status(sync):
        old_status(sync)
        if not sync.bound:
            return
        try:
            humans = []
            for entry in (sync.me, sync.remote):
                entity = sync.entities.get(entry['id'])
                if entity is None:
                    continue
                pos = entity.vectorPosition
                model = getattr(getattr(entity, 'visual', None), 'model', None)
                humans.append(dict(user_id=entry['user_id'], hero_id=entity.hero_id,
                    fashion_id=entity.fashion_id, gold=entity.gold,
                    position=[pos.x, pos.y, pos.z], model=getattr(model, 'filename', None),
                    equipment=list(entity.equipment_cache.get_current_equipment_list())))
            value = dict(match_id=sync.config['match_id'], user_id=sync.config['user_id'],
                         connected=sync.connected, error=sync.error, ack_input=sync.ack,
                         humans=humans, tick=sync.tick, applied_tick=sync.last_tick,
                         network=sync.network)
            path = battle.DOCS+'/local_phone_lan_status.json'
            with open(path+'.tmp', 'wb') as stream:
                stream.write(json.dumps(value).encode('utf8'))
            os.rename(path+'.tmp', path)
        except (IOError, OSError, AttributeError, ReferenceError, TypeError, ValueError):
            pass
    world.WorldSync.write_status = status
