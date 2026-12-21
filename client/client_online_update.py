# coding: utf-8
"""R30 online release checks. Network workers never touch engine objects."""
import json
import re
import time
try:
    from urlparse import urlsplit
    INTEGERS, STRINGS = (int, long), (str, unicode)
except ImportError:
    from urllib.parse import urlsplit
    INTEGERS, STRINGS = (int,), (str,)

MAX_RESPONSE = 65536
ACTIVE = None


def integer(value):
    return isinstance(value, INTEGERS) and not isinstance(value, bool) and 0 < value <= 2147483647


def string(value, limit):
    return isinstance(value, STRINGS) and 0 < len(value) <= limit


def validate_manifest(data, base, current, channel):
    if (not isinstance(data, dict) or type(data.get('schema')) is not int or data['schema'] != 1
            or data.get('platform') != 'android' or data.get('channel') != channel
            or not integer(data.get('current_version_code')) or data['current_version_code'] != current):
        raise ValueError('invalid release response')
    release = data.get('latest')
    if not isinstance(release, dict):
        raise ValueError('missing release')
    code, minimum = release.get('version_code'), release.get('minimum_version_code')
    if (not integer(code) or not integer(minimum) or minimum > code
            or not string(release.get('version'), 64) or not string(release.get('revision'), 128)
            or not isinstance(release.get('notes'), STRINGS) or len(release['notes']) > 16000
            or not isinstance(release.get('size'), INTEGERS) or isinstance(release['size'], bool)
            or not 0 < release['size'] <= 16*1024*1024*1024
            or not isinstance(release.get('sha256'), STRINGS)
            or not re.match(r'^[a-f0-9]{64}\Z', release['sha256'])):
        raise ValueError('invalid release metadata')
    target = release.get('apk_url')
    if not string(target, 512) or any(ord(char) < 33 or ord(char) == 127 for char in target):
        raise ValueError('invalid download URL')
    origin, parsed = urlsplit(base), urlsplit(target)
    if parsed.scheme or parsed.netloc:
        if (parsed.scheme != origin.scheme or parsed.netloc != origin.netloc
                or parsed.username or parsed.password):
            raise ValueError('foreign download origin')
        path = parsed.path
    else:
        path = target
    if (parsed.query or parsed.fragment
            or '..' in path
            or not re.match(r'^/downloads/client/[A-Za-z0-9][A-Za-z0-9._-]{0,95}\.apk\Z', path)):
        raise ValueError('invalid download path')
    available = code > current
    required = current < minimum
    if (type(data.get('update_available')) is not bool or data['update_available'] != available
            or type(data.get('required_update')) is not bool or data['required_update'] != required):
        raise ValueError('inconsistent version flags')
    value = dict((key, release[key]) for key in
        ('version_code', 'minimum_version_code', 'version', 'revision', 'notes', 'sha256', 'size'))
    value.update(apk_url=base.rstrip('/')+path, update_available=available, required_update=required)
    return value


def fetch_manifest(base, current, channel):
    try:
        import urllib2 as http
    except ImportError:
        import urllib.request as http
    url = base+'/api/client/update?platform=android&channel='+channel+'&version_code='+str(current)
    opener = http.build_opener(http.ProxyHandler({}))
    response = opener.open(http.Request(url, headers={'Accept': 'application/json'}), timeout=5)
    try:
        if urlsplit(response.geturl())[:2] != urlsplit(base)[:2]:
            raise ValueError('foreign response origin')
        raw = response.read(MAX_RESPONSE+1)
        if len(raw) > MAX_RESPONSE:
            raise ValueError('oversized update response')
        return validate_manifest(json.loads(raw.decode('utf8')), base, current, channel)
    finally:
        response.close()


class Updater(object):
    def __init__(self, version_code, revision, channel, endpoint, spawn, allowed, notify, offer, changed=None):
        if not integer(version_code) or channel != 'stable':
            raise ValueError('invalid local release')
        self.version_code, self.revision, self.channel = version_code, revision, channel
        self.endpoint, self.spawn, self.allowed = endpoint, spawn, allowed
        self.notify, self.offer, self.changed = notify, offer, changed
        self.busy, self.auto_started = False, False
        self.results, self.latest, self.pending = [], None, None
        self.prompted, self.sequence = set(), 0
        self.state = dict(schema=1, version_code=version_code, revision=revision,
            channel=channel, phase='idle', requests=0, prompts=0, manual_checks=0, error=None)

    def publish(self, **values):
        self.state.update(values)
        if self.changed:
            self.changed(dict(self.state))

    def check(self, manual=False):
        if not self.allowed():
            if manual:
                self.notify(u'请在登录页或大厅检查更新')
            return False
        if self.busy:
            if manual:
                self.notify(u'正在检查更新…')
            return False
        self.auto_started = True
        base = self.endpoint().rstrip('/')
        parsed = urlsplit(base)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc or parsed.path or parsed.query or parsed.fragment:
            self.publish(phase='error', error='invalid_endpoint')
            return False
        self.busy, self.sequence = True, self.sequence+1
        token = self.sequence
        self.publish(phase='checking', error=None, requests=self.state['requests']+1,
            manual_checks=self.state['manual_checks']+int(manual))
        if manual:
            self.notify(u'正在检查更新…')
        def worker():
            try:
                result = fetch_manifest(base, self.version_code, self.channel)
                item = (token, base, manual, True, result)
            except Exception as error:
                item = (token, base, manual, False,
                    'invalid_response' if isinstance(error, ValueError) else 'network')
            self.results.append(item)
        try:
            self.spawn(worker)
        except Exception:
            self.busy = False
            self.publish(phase='error', error='worker_start')
            return False
        return True

    def tick(self):
        while self.results:
            token, base, manual, ok, value = self.results.pop(0)
            if token != self.sequence:
                continue
            self.busy = False
            if base != self.endpoint().rstrip('/'):
                self.publish(phase='idle', error='endpoint_changed')
                continue
            if not ok:
                self.publish(phase='error', error=value)
                if manual and self.allowed():
                    self.notify(u'检查更新失败，请稍后重试')
                continue
            self.latest = value
            self.publish(phase='available' if value['update_available'] else 'current',
                error=None, latest_version_code=value['version_code'], latest_version=value['version'],
                checked_at=time.time())
            if value['update_available']:
                if manual or value['version_code'] not in self.prompted:
                    self.pending = (value, manual, base)
            elif manual and self.allowed():
                self.notify(u'当前已是最新版本（%s）' % self.revision)
        if self.pending and self.allowed():
            release, manual, base = self.pending
            self.pending = None
            if base != self.endpoint().rstrip('/'):
                self.latest = None
                self.publish(phase='idle', error='endpoint_changed')
                return
            self.prompted.add(release['version_code'])
            self.publish(phase='available', prompts=self.state['prompts']+1)
            self.offer(release)
        if not self.auto_started and self.allowed():
            self.check(False)


def utf8(value):
    try:
        return value.encode('utf8') if isinstance(value, unicode) else str(value)
    except NameError:
        return value


def update_message(release, current):
    # The native confirmation UI has a fixed body, with no scrolling/resizing.
    notes = [line.strip() for line in release['notes'].splitlines() if line.strip()]
    notes = [line[:28] for line in notes[:2]]
    while len(notes) < 2:
        notes.append(u'')
    version = u' '.join(release['version'].split())[:16]
    return u'当前 R%d → %s · 约 %.2f GB\n%s\n%s\n下载后按系统提示覆盖安装，保留账号' % (
        current, version, release['size']/float(1024**3), notes[0], notes[1])


def attach(runtime_globals, version_code, revision, channel='stable'):
    """Called once after the final endpoint/revision literals are assigned."""
    global ACTIVE
    if ACTIVE is not None:
        return ACTIVE
    import moba
    import threading
    import game3d
    controller = None
    canvas = [None, None]

    def endpoint():
        return 'http://'+runtime_globals['_local_server_ip']()+':18765'

    def allowed():
        sync = getattr(moba, '_local_hero_sync', None)
        if sync and getattr(sync, 'running', False) and not getattr(sync, 'completed', False):
            return False
        state = type(getattr(getattr(moba, 'g_game_ctrl', None), 'current_state', None)).__name__
        return bool(state == 'HomeBaseState' or 'login' in state.lower())

    def notify(value):
        moba.show_tip(utf8(value), 4)

    def spawn(worker):
        thread = threading.Thread(target=worker)
        thread.daemon = True
        thread.start()

    def changed(state):
        # Small diagnostics only on a state transition; no credentials or frame polling.
        try:
            import os
            target = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/local_update_status.json'
            with open(target+'.tmp', 'wb') as stream:
                stream.write(json.dumps(state, allow_nan=False).encode('utf8'))
            os.rename(target+'.tmp', target)
        except Exception:
            pass
        moba._local_online_update_status = state

    def offer(release):
        from ui.common_ui import CommonUIMgr
        message = update_message(release, version_code)
        def download(*unused):
            if not allowed():
                notify(u'请结束当前对局后再下载更新')
                return
            # Revalidate the URL/metadata held by this dialog before opening it.
            if not release['apk_url'].startswith(endpoint()+'/downloads/client/'):
                notify(u'服务器地址已改变，请重新检查更新')
                return
            try:
                game3d.open_url(utf8(release['apk_url']))
                controller.publish(last_action='download_opened', offered_version_code=release['version_code'])
            except Exception:
                controller.publish(last_action='download_failed')
                notify(u'无法打开下载，请稍后重试')
        CommonUIMgr.getInstance().show_confirm_cancel_ui(utf8(message),
            confirm_cb=download, confirm_btn_txt=utf8(u'下载更新'), cancel_btn_txt=utf8(u'稍后'),
            title=utf8(u'发现新版本'))

    controller = Updater(version_code, revision, channel, endpoint, spawn, allowed, notify, offer, changed)
    ACTIVE = controller

    def mount(root):
        if root is None or root is canvas[0]:
            return
        from cocosui import cc, ccui
        node = ccui.Layout.create()
        node.setContentSize(cc.Size(1920, 1080))
        size = root.getContentSize()
        node.setScaleX(size.width/1920.)
        node.setScaleY(size.height/1080.)
        node.setLocalZOrder(18000)
        root.addChild(node)
        hit = ccui.Layout.create()
        hit.setContentSize(cc.Size(280, 60))
        hit.setPosition(cc.Vec2(1540, 125))
        hit.setBackGroundColorType(1)
        hit.setBackGroundColor(cc.Color3B(35, 99, 143))
        hit.setTouchEnabled(True)
        node.addChild(hit)
        label = ccui.Text.create(utf8(u'检查更新 · R%d' % version_code), '', 26)
        label.setPosition(cc.Vec2(140, 30))
        hit.addChild(label)
        def touched(sender, event):
            if event == ccui.WIDGET_TOUCHEVENTTYPE_ENDED:
                controller.check(True)
        hit.addTouchEventListener(touched)
        canvas[:] = [root, node]

    original_prepare = runtime_globals.get('_local_prepare_login_memory')
    if callable(original_prepare):
        def prepare(ui):
            result = original_prepare(ui)
            mount(ui.widget)
            return result
        runtime_globals['_local_prepare_login_memory'] = prepare

    def tick():
        try:
            if allowed():
                root = getattr(getattr(getattr(moba, 'g_ui_mgr', None), 'cur_ui', None), 'widget', None)
                if root is not None:
                    mount(root)
                controller.tick()
            elif controller.results:
                controller.tick()  # Store the result; defer its dialog until a safe UI.
        except Exception as error:
            controller.publish(error='ui_'+type(error).__name__)
            print('[ONLINE_UPDATE_UI_ERROR] '+type(error).__name__)
        moba.callback(1., tick)
    controller.publish()
    moba.callback(1., tick)
    return controller
