# coding: utf-8
"""Packaged native room UI. Network workers never touch engine objects."""
import json
import threading
import time
import traceback
import os

ACTIVE = None


def _abandon_path():
    import local_battle_sync
    return os.path.join(local_battle_sync.DOCS, 'local_abandoned_match.json')


def mark_abandoned(match_id):
    # This contains only a match identifier, never an account or session token.
    with open(_abandon_path(), 'wb') as stream:
        stream.write(json.dumps({'match_id': match_id}).encode('utf8'))


def pending_abandon():
    try:
        with open(_abandon_path(), 'rb') as stream:
            return json.loads(stream.read(4096)).get('match_id')
    except (IOError, ValueError, TypeError):
        return None


def clear_abandon():
    try:
        os.remove(_abandon_path())
    except OSError:
        pass


def text(value):
    return value.encode('utf8') if isinstance(value, unicode) else str(value)


def label(parent, value, x, y, size=30):
    from cocosui import cc, ccui
    node = ccui.Text.create(text(value), '', size)
    node.setPosition(cc.Vec2(x, y))
    parent.addChild(node)
    return node


def panel(parent, x, y, width, height, color):
    from cocosui import cc, ccui
    node = ccui.Layout.create()
    node.setContentSize(cc.Size(width, height))
    node.setPosition(cc.Vec2(x, y))
    node.setBackGroundColorType(1)
    node.setBackGroundColor(cc.Color3B(*color))
    node.setTouchEnabled(True)
    parent.addChild(node)
    return node


def button(parent, value, x, y, width, callback):
    from cocosui import ccui
    node = panel(parent, x, y, width, 66, (35, 99, 143))
    label(node, value, width / 2, 33, 28)
    def touched(sender, event):
        if event == ccui.WIDGET_TOUCHEVENTTYPE_ENDED:
            callback()
    node.addTouchEventListener(touched)
    return node


def field(parent, placeholder, x, y, width=430):
    from cocosui import cc, ccui
    box = panel(parent, x, y, width, 66, (47, 54, 69))
    node = ccui.TextField.create(text(placeholder), '', 30)
    node.setPosition(cc.Vec2(width / 2, 33))
    node.setTouchEnabled(True)
    box.addChild(node)
    return node


def install_login_server(ui, get_host):
    """The address can be changed before credentials or tickets are sent."""
    import moba
    from cocosui import cc
    root = ui.widget
    host_field = field(root, u'服务器 IPv4 地址', 680, 80, 480)
    host_field.setString(get_host())
    label(root, u'联机服务器（双方填写同一地址）', 920, 170, 26)
    def save():
        import os
        host = host_field.getString().strip()
        parts = host.split('.')
        if len(parts) != 4 or any(not p.isdigit() or not 0 <= int(p) <= 255 for p in parts):
            ui.show_tip(text(u'请输入正确的 IPv4 地址'), 3)
            return
        host = '.'.join(str(int(p)) for p in parts)
        from local_battle_sync import DOCS
        path = DOCS + '/server_connection.json'
        with open(path + '.tmp', 'wb') as stream:
            stream.write(json.dumps({'server_ip': host}))
        os.rename(path + '.tmp', path)
        ui.show_tip(text(u'服务器地址已保存'), 3)
    button(root, u'保存地址', 1200, 80, 200, save)


class RoomsUI(object):
    def __init__(self, auth):
        self.auth = auth
        self.root = None
        self.canvas = None
        self.overlay = None
        self.opened = False
        self.busy = False
        self.results = []
        self.room = None
        self.catalog = []
        self.notice = u'创建房间后，把六位房间码发给朋友。'
        self.page = 0
        self.picking = False
        self.next_poll = 0
        self.started = set()
        self.in_match = False
        self._initial_room_state = True
        self._recovery_match = None
        self._recovery_prompt_open = False
        self._resume_match = None
        self.alive = True
        self.request('/api/game/profile', None, 'profile')
        self.tick()

    def request(self, path, body=None, action='state'):
        if self.busy:
            return
        self.busy = True
        def worker():
            import urllib2
            try:
                payload = None if body is None else json.dumps(body)
                req = urllib2.Request(self.auth['url'] + path, payload,
                    {'Content-Type': 'application/json',
                     'Cookie': 'local_session=' + self.auth['session']})
                response = urllib2.urlopen(req, timeout=6)
                try:
                    value = json.loads(response.read(524288))
                finally:
                    response.close()
                self.results.append((action, True, value))
            except urllib2.HTTPError as error:
                try:
                    value = json.loads(error.read(8192)).get('error', u'请求失败')
                except Exception:
                    value = u'服务器请求失败'
                error.close()
                self.results.append((action, False, value))
            except Exception:
                self.results.append((action, False, u'连接失败，请检查服务器和网络'))
        thread = threading.Thread(target=worker)
        thread.daemon = True
        thread.start()

    def action(self, name, body=None):
        if self.busy:
            return
        self.notice = u'正在连接服务器…'
        self.request('/api/rooms/' + name, body or {}, name)

    def toggle(self):
        self.opened = not self.opened
        self.draw()

    def choose(self, hero):
        self.picking = False
        self.action('select', {'hero_id': hero})

    def hero_name(self, hero):
        for row in self.catalog:
            if row['id'] == hero:
                return row.get('name', unicode(hero))
        return unicode(hero)

    def draw(self):
        import moba
        if self.overlay is not None:
            self.overlay.removeFromParent()
            self.overlay = None
        if not self.opened or self.root is None:
            return
        self.overlay = panel(self.canvas, 160, 120, 1600, 840, (20, 26, 40))
        self.overlay.setLocalZOrder(10001)
        box = self.overlay
        label(box, u'双人联机 · 组队打人机', 800, 787, 42)
        button(box, u'收起', 1390, 748, 170, self.toggle)
        label(box, self.notice, 800, 80, 26)
        if self.picking:
            label(box, u'选择英雄（选择后双方需要重新准备）', 800, 700)
            for i, hero in enumerate(self.catalog[self.page * 20:(self.page + 1) * 20]):
                button(box, hero.get('name', unicode(hero['id'])),
                       60 + (i % 5) * 300, 570 - (i // 5) * 105, 270,
                       lambda h=hero['id']: self.choose(h))
            def page(delta):
                self.page = max(0, min((len(self.catalog) - 1) // 20, self.page + delta))
                self.draw()
            button(box, u'上一页', 450, 145, 240, lambda: page(-1))
            button(box, u'下一页', 900, 145, 240, lambda: page(1))
            return
        if not self.room:
            label(box, u'两人登录不同账号，连接同一台服务器', 800, 665, 32)
            button(box, u'创建组队房间', 560, 510, 480,
                   lambda: self.action('create', {'teams': 'together'}))
            self.code_field = field(box, u'输入六位房间码', 410, 355, 450)
            button(box, u'加入房间', 910, 355, 280,
                   lambda: self.action('join', {'code': self.code_field.getString().strip()}))
            label(box, u'服务地址：' + self.auth['url'], 800, 250, 26)
            return
        room = self.room
        label(box, u'房间码  ' + room['code'], 800, 682, 52)
        players = sorted(room['players'].values(), key=lambda p: p['user_id'] != room['host'])
        for i, player in enumerate(players):
            line = u'%s  /  %s  /  %s' % (player['nickname'],
                self.hero_name(player['hero_id']), u'已准备' if player['ready'] else u'未准备')
            label(box, line, 800, 575 - i * 95, 34)
        if len(players) == 1:
            label(box, u'等待朋友输入房间码加入…', 800, 480)
        if room['phase'] == 'waiting':
            def picking():
                self.picking = True
                self.draw()
            button(box, u'选择英雄', 240, 300, 300, picking)
            me = next(p for p in players if p['user_id'] == self.auth['user_id'])
            button(box, u'取消准备' if me['ready'] else u'准备开战', 650, 300, 300,
                   lambda: self.action('ready', {'ready': not me['ready'], 'revision': room['revision']}))
        else:
            label(box, u'双方已准备，正在进入共同战斗…', 800, 345)
        button(box, u'离开房间', 1060, 300, 300, lambda: self.action('leave'))
        label(box, u'双方准备后自动开始；你们同队，其余八个位置由人机补齐', 800, 205, 27)

    def consume(self):
        import moba
        while self.results:
            action, ok, value = self.results.pop(0)
            self.busy = False
            if not ok:
                self.notice = value
                if action == 'leave' and (u'尚未加入' in value or u'不存在' in value):
                    # The other player may already have closed the room.
                    # Treat this as an idempotent successful leave.
                    self.room = None
                    clear_abandon()
                    self.notice = u'旧对局已结束，可创建或加入新房间'
                if action == 'state' and (u'尚未加入' in value or u'不存在' in value):
                    self.room = None
                    clear_abandon()
                    self._initial_room_state = False
                if action != 'state':
                    moba.show_tip(text(value), 4)
            elif action == 'profile':
                self.auth['user_id'] = value['role']['user_id']
                owned = value['role']['heroes']
                self.catalog = [r for r in value['catalog'] if r['id'] in owned]
                self.request('/api/rooms/state', None, 'state')
            elif action == 'leave':
                self.room = None
                clear_abandon()
                self.notice = u'已离开房间，可创建或加入新房间'
            else:
                self.room = value
                self.notice = u'选好英雄后，两人都点击准备开战'
                if action == 'state' and self._initial_room_state:
                    self._initial_room_state = False
                    old_match = value.get('match') if isinstance(value, dict) else None
                    if old_match and old_match.get('id'):
                        self._recovery_match = old_match['id']
            # Polls only repaint when room content changes, preserving keyboard input.
            if action != 'state' or self.room != getattr(self, '_painted_room', None):
                self.draw()
                self._painted_room = self.room
        room = self.room
        if (room and room.get('match') and
                pending_abandon() == room['match']['id']):
            if not self.busy and not self.in_match:
                self.action('leave')
            return
        if (room and room.get('match') and self._recovery_match == room['match']['id']
                and self._resume_match != self._recovery_match):
            if not self._recovery_prompt_open and not self.busy:
                from ui.common_ui import CommonUIMgr
                self._recovery_prompt_open = True
                match_id = self._recovery_match
                def abandon():
                    self._recovery_prompt_open = False
                    if self.alive and self._recovery_match == match_id:
                        self.action('leave')
                def resume():
                    self._recovery_prompt_open = False
                    if self.alive and self._recovery_match == match_id:
                        self._resume_match = match_id
                # Keep native callback references alive until the popup closes.
                self._recovery_callbacks = (abandon, resume)
                CommonUIMgr.get_ui('common_pop').show_question(
                    text(u'发现未结束的旧对局。确定退出旧对局并返回房间？取消将尝试重新进入。'),
                    confirm_cb=abandon, cancel_cb=resume)
            return
        if room and room.get('match') and room['match']['id'] not in self.started:
            match = room['match']
            if not match.get('lineup'):
                self.notice = u'电脑服务版本过旧，请更新服务后重新创建房间'
                return
            import local_battle_sync
            self.started.add(match['id'])
            self.in_match = True
            self.opened = False
            self.draw()
            config = dict(url=self.auth['url'], session=self.auth['session'],
                user_id=self.auth['user_id'], host=room['host'], match_id=match['id'],
                lineup=match['lineup'], world_sync=True, authority=match.get('authority'),
                loadout_sync=bool(match.get('loadout_sync')),
                loadout_revision=match.get('loadout_revision', 1),
                loadout_locked=bool(match.get('loadout_locked')))
            local_battle_sync.launch(config)
            print('[LOCAL_ROOM_LAUNCH] ' + match['id'])

    def tick(self):
        import moba
        if not self.alive:
            return
        try:
            self.consume()
            state = getattr(moba.g_game_ctrl, 'current_state', None).__class__.__name__
            lobby = state == 'HomeBaseState' and bool(moba.avatar)
            current = getattr(getattr(moba.g_ui_mgr, 'cur_ui', None), 'widget', None) if lobby else None
            if current is not self.root:
                self.root = current
                self.overlay = None
                if current is not None:
                    from cocosui import cc, ccui
                    self.canvas = ccui.Layout.create()
                    self.canvas.setContentSize(cc.Size(1920, 1080))
                    size = current.getContentSize()
                    self.canvas.setScaleX(size.width / 1920.)
                    self.canvas.setScaleY(size.height / 1080.)
                    self.canvas.setLocalZOrder(10000)
                    current.addChild(self.canvas)
                    entry = button(self.canvas, u'双人联机', 1540, 840, 280, self.toggle)
                    entry.setLocalZOrder(10000)
                    print('[LOCAL_ROOM_ENTRY] state=' + state + ' size=' + repr(current.getContentSize()))
                    self.draw()
            sync = getattr(moba, '_local_hero_sync', None)
            if self.in_match and sync and (getattr(sync, 'completed', False) or sync.error) and lobby:
                sync.stop()
                moba._local_hero_sync = None
                self.in_match = False
                self.opened = True
                self.action('leave')
            if not self.in_match and not self.busy and self.catalog and time.time() >= self.next_poll:
                self.next_poll = time.time() + 2
                if self.room or self.opened:
                    self.request('/api/rooms/state', None, 'state')
        except Exception:
            print('[LOCAL_ROOM_UI_ERROR] ' + traceback.format_exc())
        moba.callback(.25, self.tick)


def install(auth):
    global ACTIVE
    if ACTIVE:
        ACTIVE.alive = False
    print('[LOCAL_ROOM_INSTALL]')
    ACTIVE = RoomsUI(auth)
