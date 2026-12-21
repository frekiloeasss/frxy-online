# coding: utf-8
"""User-selected IPv4 peer over an existing VPN; Python 2.7 engine compatible."""
import json
import os
import socket
import threading
import time

import local_peer_transport as base

PATH = '/data/data/com.netease.frxy/files/local_network/virtual_peer.json'
DEFAULT_PORT = 27888
UI = None
ENABLED = False
try:
    string_types = (str, unicode)
except NameError:
    string_types = (str,)


def defaults():
    return dict(version=1, mode='auto', peer_ip='', port=DEFAULT_PORT)


def validate_ip(value):
    if not isinstance(value, string_types):
        raise ValueError('ip')
    parts = value.strip().split('.')
    if len(parts) != 4 or any(not p or len(p) > 3 or any(c not in '0123456789' for c in p) for p in parts):
        raise ValueError('ip')
    numbers = [int(p) for p in parts]
    if any(n > 255 for n in numbers) or numbers[0] == 0 or numbers[0] == 127 or numbers[0] >= 224:
        raise ValueError('ip')
    # Pgy assigns 172.10.x.x through 172.255.x.x, including addresses outside
    # RFC1918. These are valid only as the peer's VPN-assigned endpoint here.
    # See https://service.oray.com/question/6216.html (172.12.146.172 example)
    # and https://pgy.oray.com/news/8729.html (published allocation range).
    supported = (numbers[0] == 10 or numbers[:2] == [192, 168]
                 or numbers[0] == 172 and numbers[1] >= 10
                 or numbers[0] == 100 and 64 <= numbers[1] <= 127)
    if not supported:
        raise ValueError('network_ip')
    return '.'.join(str(n) for n in numbers)


def validate_port(value):
    if isinstance(value, bool):
        raise ValueError('port')
    raw = str(value).strip()
    if not raw or len(raw) > 5 or any(c not in '0123456789' for c in raw):
        raise ValueError('port')
    port = int(raw)
    if not 1024 <= port <= 65535:
        raise ValueError('port')
    return port


def load():
    try:
        with open(PATH, 'rb') as stream:
            raw = stream.read(2049)
        if len(raw) > 2048:
            return defaults()
        value = json.loads(raw)
        if value.get('version') != 1 or value.get('mode') not in ('auto', 'custom'):
            return defaults()
        if value['mode'] == 'auto':
            return defaults()
        return dict(version=1, mode='custom', peer_ip=validate_ip(value['peer_ip']),
                    port=validate_port(value['port']))
    except (IOError, OSError, ValueError, TypeError, KeyError, AttributeError):
        return defaults()


def save(mode, peer_ip='', port=DEFAULT_PORT):
    if mode not in ('auto', 'custom'):
        raise ValueError('mode')
    value = defaults() if mode == 'auto' else dict(version=1, mode=mode,
        peer_ip=validate_ip(peer_ip), port=validate_port(port))
    directory = os.path.dirname(PATH)
    if not os.path.isdir(directory):
        os.makedirs(directory, 0o700)
    temp = PATH + '.tmp'
    descriptor = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(json.dumps(value, separators=(',', ':')).encode('ascii'))
            stream.flush()
            os.fsync(stream.fileno())
        getattr(os, 'replace', os.rename)(temp, PATH)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return value


class ManualPeer(base.UDPPeer):
    def __init__(self, config, setting):
        # Copy once: edits apply to the next match, never midway through a game.
        raise RuntimeError('P2P_DISABLED')
        self.setting = dict(setting)
        super(ManualPeer, self).__init__(config)
        self.metrics['manual'] = True

    def open_socket(self, config):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            sock.bind(('', self.setting['port']))
            return sock
        except Exception:
            sock.close()
            raise

    def accepts(self, address):
        return tuple(address) == (self.setting['peer_ip'], self.setting['port'])

    def discover(self):
        try:
            import urllib2 as http
        except ImportError:
            import urllib.request as http
        self.targets = [(self.setting['peer_ip'], self.setting['port'])]
        while self.running:
            try:
                # Only the original authenticated room service supplies the key.
                # No account cookie, password or ticket is sent to the typed IP.
                payload = dict(match_id=self.config['match_id'], candidates=[])
                request = http.Request(self.config['url'] + '/api/battle/peer',
                    json.dumps(payload).encode('utf8'), {'Content-Type': 'application/json',
                    'Cookie': 'local_session=' + self.config['session']})
                response = http.urlopen(request, timeout=2)
                try:
                    result = json.loads(response.read(4096))
                finally:
                    response.close()
                key = result.get('key', '')
                if (result.get('match_id') != self.config['match_id'] or not isinstance(key, string_types)
                        or len(key) != 64 or any(c not in '0123456789abcdef' for c in key)):
                    raise ValueError('invalid peer admission')
                with self.lock:
                    if not self.frames:
                        self.frames = base.Frames((key + self.config['match_id']).encode('ascii'), self.remote)
                    self.metrics['manual'] = True
                    self.metrics['signal_error'] = None
                    self.metrics['peer_candidates'] = 1
                self.send(dict(kind='probe'))
            except Exception as error:
                self.metrics['signal_error'] = type(error).__name__
            for _ in range(10):
                if not self.running:
                    return
                time.sleep(.1)


class UnavailablePeer(object):
    def __init__(self, config):
        self.running = True
        self.host = config['user_id'] == config['host']
        self.metrics = dict(manual=True, manual_error='bind_failed', route='relay', relay_frames=0)

    def healthy(self):
        return False

    def publish(self, frame):
        pass

    def close(self):
        self.running = False


def make_peer(config, automatic):
    raise RuntimeError('P2P_DISABLED')
    setting = load()
    if setting['mode'] != 'custom':
        return automatic(config)
    try:
        peer = ManualPeer(config, setting)
    except socket.error:
        peer = UnavailablePeer(config)
    # RTC uses the same registry as its existing status / cleanup hooks.
    base.ACTIVE[config['match_id']] = peer
    return peer


class SettingsUI(object):
    def __init__(self):
        self.root = self.canvas = self.dialog = None
        self.tick()

    def close(self):
        if self.dialog is not None:
            self.dialog.removeFromParent()
        self.dialog = None

    def open(self):
        import local_room_ui as w
        self.close()
        setting = load()
        box = w.panel(self.canvas, 240, 150, 1440, 780, (22, 31, 47))
        box.setLocalZOrder(20)
        self.dialog = box
        w.label(box, u'联机设置 · 虚拟局域网', 720, 720, 42)
        mode = u'自定义虚拟 IP' if setting['mode'] == 'custom' else u'自动连接'
        w.label(box, u'当前模式：' + mode + u'（保存后下一局生效）', 720, 650, 29)
        w.label(box, u'对方手机的虚拟 IPv4', 720, 575, 30)
        self.ip = w.field(box, u'填写蒲公英等组网软件中对方的虚拟 IPv4', 220, 475, 1000)
        self.ip.setString(w.text(setting['peer_ip']))
        w.label(box, u'联机端口（双方填写相同数值）', 720, 425, 28)
        self.port = w.field(box, u'27888', 490, 330, 460)
        self.port.setString(str(setting['port']))
        w.label(box, u'两台手机先在蒲公英等软件中加入同一网络，再互填对方虚拟 IP。', 720, 285, 25)
        w.label(box, u'此设置用于战斗状态传输；账号、房间和可靠事件仍连接原服务器。', 720, 245, 24)
        self.notice = w.label(box, u'支持蒲公英、Tailscale、ZeroTier 及局域网地址；连接失败自动回退。', 720, 194, 23)
        w.button(box, u'保存并启用', 115, 75, 360, lambda: self.commit('custom'))
        w.button(box, u'恢复自动', 540, 75, 360, lambda: self.commit('auto'))
        w.button(box, u'关闭', 965, 75, 360, self.close)

    def commit(self, mode):
        import local_room_ui as w
        try:
            setting = save(mode, self.ip.getString(), self.port.getString())
        except ValueError as error:
            tip = { 'ip': u'请输入完整的虚拟 IPv4 地址，不要填写网址或端口。',
                    'network_ip': u'请填写蒲公英、Tailscale、ZeroTier 分配的或局域网内的 IPv4 地址。',
                    'port': u'端口必须是 1024～65535 之间的整数。' }.get(str(error), u'请检查填写内容。')
            self.notice.setString(w.text(tip))
            return
        except (IOError, OSError):
            self.notice.setString(w.text(u'保存失败，请检查设备存储空间后重试。'))
            return
        self.open()
        self.notice.setString(w.text(u'已保存，下一局使用自定义地址。' if setting['mode'] == 'custom' else u'已恢复自动连接，下一局生效。'))
        print('[VIRTUAL_NETWORK_SAVED] mode=' + setting['mode'])

    def tick(self):
        import moba
        try:
            from cocosui import cc, ccui
            import local_room_ui as w
            state = getattr(moba.g_game_ctrl, 'current_state', None).__class__.__name__
            view = getattr(moba.g_ui_mgr, 'cur_ui', None)
            import local_native_rooms
            rooms = local_native_rooms.ACTIVE
            allowed = (state == 'HomeBaseState' and bool(moba.avatar)
                       and not (rooms and (rooms.in_match or rooms.picking or rooms.returning_from_pick)))
            root = getattr(view, 'widget', None) if allowed else None
            if root is not self.root:
                # Old native UI objects can already have been released.
                if self.canvas is not None:
                    try:
                        self.canvas.removeFromParent()
                    except (RuntimeError, ReferenceError):
                        pass
                self.root, self.canvas, self.dialog = root, None, None
                if root is not None:
                    canvas = ccui.Layout.create()
                    canvas.setContentSize(cc.Size(1920, 1080))
                    size = root.getContentSize()
                    canvas.setScaleX(size.width / 1920.)
                    canvas.setScaleY(size.height / 1080.)
                    canvas.setLocalZOrder(31000)
                    root.addChild(canvas)
                    self.canvas = canvas
        except Exception:
            print('[VIRTUAL_NETWORK_UI_ERROR]')
            self.root = self.canvas = self.dialog = None
        moba.callback(.5, self.tick)


def enable():
    return  # P2P_DISABLED: do not install virtual network routing or UI
    global ENABLED, UI
    if ENABLED:
        return
    ENABLED = True
    automatic = base.Peer
    base.Peer = lambda config: make_peer(config, automatic)
    import local_battle_sync as battle
    previous = battle.HeroSync.update_network_label
    def label(sync):
        previous(sync)
        peer = base.ACTIVE.get(sync.config['match_id'])
        node = getattr(sync, 'network_label', None)
        if not peer or not peer.metrics.get('manual') or not node:
            return
        if peer.healthy():
            caption = u'虚拟IP状态通道 %.0fms' % peer.metrics.get('p2p_rtt_ms', 0)
        elif peer.metrics.get('manual_error') == 'bind_failed':
            caption = u'虚拟IP端口不可用 · 已回退'
        else:
            caption = u'虚拟IP未连通 · 服务器中转'
        # An overlay VPN can itself relay; never claim a physical direct route.
        node.setString((caption + u' | 可靠通道 %.0fms' % sync.network.get('rtt_ms', 0)).encode('utf8'))
    battle.HeroSync.update_network_label = label
    UI = SettingsUI()
