# coding: utf-8
"""Python 2.7/3 resource transport. The worker never accesses engine objects."""
import hashlib
import json
import os
import re
import threading
import time
try:
    import urllib2 as http
except ImportError:
    import urllib.request as http

VERSION = 'skins-r7'
MANIFEST_SHA256 = '5601fa1f09c8128b73aa4d02e663c97ed1e5656698d34ee91c5c03bb259012c9'
replace = getattr(os, 'replace', os.rename)


def valid_name(name):
    return name in ('hero_nip.npk', 'res.npk', 'sfx.npk', 'wwise.npk', 'chinese_prc.npk') or bool(re.match(r'^res_nip/char/charselect/[0-9]{5}\.npk$', name))


def checksum(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


class Download(object):
    def __init__(self, docs, url, manifest_hash=MANIFEST_SHA256):
        self.docs, self.url, self.manifest_hash = docs, url.rstrip('/') + '/resources/' + VERSION, manifest_hash
        self.phase, self.error = 'checking', ''
        self.done, self.total, self.current = 0, 0, ''
        self.files, self.pending = [], []
        self.pause = False
        self.changed = False
        self.marker = os.path.join(docs, 'local_resource_online_r7.json')
        self.cache = {}

    def start(self, download=False):
        if getattr(self, 'thread', None) and self.thread.is_alive():
            return
        self.pause = False
        self.phase = 'downloading' if download else 'checking'
        self.error = ''
        self.thread = threading.Thread(target=self.run, args=(download,))
        self.thread.daemon = True
        self.thread.start()

    def load_manifest(self):
        # A pinned digest prevents a modified HTTP manifest from redirecting writes.
        cached = os.path.join(self.docs, 'local_resource_manifest_r7.json')
        raw = b''
        if os.path.isfile(cached):
            with open(cached, 'rb') as stream:
                raw = stream.read(262145)
        if hashlib.sha256(raw).hexdigest() != self.manifest_hash:
            response = http.urlopen(self.url + '/manifest.json', timeout=20)
            try:
                raw = response.read(262145)
            finally:
                response.close()
        if len(raw) > 262144 or hashlib.sha256(raw).hexdigest() != self.manifest_hash:
            raise ValueError('manifest checksum')
        manifest = json.loads(raw)
        names = set()
        for entry in manifest['files']:
            name = entry['path']
            if not valid_name(name) or name in names or not 0 < entry['size'] < 2147483647 or not re.match(r'^[a-f0-9]{64}$', entry['sha256']):
                raise ValueError('invalid manifest entry')
            names.add(name)
        self.files = manifest['files']
        with open(cached + '.tmp', 'wb') as stream:
            stream.write(raw)
        replace(cached + '.tmp', cached)

    def stamp(self, entry, path):
        return [entry['sha256'], os.path.getsize(path), os.path.getmtime(path)]

    def save(self):
        with open(self.marker + '.tmp', 'wb') as stream:
            stream.write(json.dumps(self.cache).encode('ascii'))
        replace(self.marker + '.tmp', self.marker)

    def run(self, download):
        try:
            self.load_manifest()
            try:
                with open(self.marker, 'rb') as stream:
                    self.cache = json.load(stream)
            except (IOError, ValueError):
                self.cache = {}
            self.done, self.pending = 0, []
            self.total = sum(entry['size'] for entry in self.files)
            for entry in self.files:
                self.current = entry['path']
                path = os.path.join(self.docs, entry['path'])
                exists = os.path.isfile(path) and os.path.getsize(path) == entry['size']
                if exists and (self.cache.get(entry['path']) == self.stamp(entry, path) or checksum(path) == entry['sha256']):
                    self.cache[entry['path']] = self.stamp(entry, path)
                    self.done += entry['size']
                else:
                    self.pending.append(entry)
            self.save()
            if self.pending and not download:
                self.phase = 'waiting'
                return
            for entry in self.pending:
                if self.pause:
                    self.phase = 'paused'
                    return
                self.current = entry['path']
                before = self.done
                self.fetch(entry)
                if self.pause:
                    self.phase = 'paused'
                    return
                self.done = before + entry['size']
                self.changed = True
                self.cache[entry['path']] = self.stamp(entry, os.path.join(self.docs, entry['path']))
                self.save()
            self.phase = 'complete'
        except Exception as error:
            self.error = str(error)
            self.phase = 'error'
            print('[RESOURCE_DOWNLOAD_ERROR] ' + repr(error))

    def fetch(self, entry):
        path = os.path.join(self.docs, entry['path'])
        parent = os.path.dirname(path)
        if not os.path.isdir(parent):
            os.makedirs(parent)
        partial = path + '.download-' + entry['sha256'][:12]
        offset = os.path.getsize(partial) if os.path.isfile(partial) else 0
        if offset > entry['size']:
            os.remove(partial)
            offset = 0
        base_done = self.done
        if offset < entry['size']:
            headers = {'Range': 'bytes=%d-' % offset} if offset else {}
            response = http.urlopen(http.Request(self.url + '/' + entry['sha256'] + '.npk', headers=headers), timeout=25)
            try:
                if offset and response.getcode() == 206:
                    expected = 'bytes %d-%d/%d' % (offset, entry['size'] - 1, entry['size'])
                    if response.headers.get('Content-Range') != expected:
                        raise ValueError('invalid range response')
                elif response.getcode() == 200:
                    offset = 0
                else:
                    raise ValueError('invalid HTTP response')
                with open(partial, 'ab' if offset else 'wb') as stream:
                    while offset < entry['size']:
                        if self.pause:
                            return
                        block = response.read(min(262144, entry['size'] - offset))
                        if not block:
                            raise IOError('download interrupted')
                        stream.write(block)
                        offset += len(block)
                        self.done = base_done + offset
                    stream.flush()
                    os.fsync(stream.fileno())
            finally:
                response.close()
        if checksum(partial) != entry['sha256']:
            os.remove(partial)
            raise ValueError('resource checksum; retry download')
        # Android rename replaces atomically; the old good resource survives failures.
        replace(partial, path)


def enable(login):
    import game3d
    import moba
    import local_room_ui as widgets
    from cocosui import cc
    resource_host = '202.104.24.74'
    try:
        with open(os.path.join(game3d.get_doc_dir(), 'server_connection.json'), 'rb') as stream:
            resource_host = json.load(stream).get('server_ip') or resource_host
    except (IOError, ValueError, TypeError, AttributeError):
        pass
    controller = Download(game3d.get_doc_dir(), 'http://%s:18765' % resource_host)
    state = {'panel': None, 'root': None, 'active': False, 'last': None}

    def gate():
        if state['active']:
            return
        state['root'], state['panel'], state['last'] = None, None, None
        state['active'] = True
        controller.start()
        tick()

    def action():
        if controller.phase in ('waiting', 'paused', 'error'):
            controller.start(True)
        elif controller.phase == 'downloading':
            controller.pause = True
        elif controller.phase == 'complete':
            if controller.changed:
                moba.show_tip(u'资源下载完成，请完全退出并重新打开游戏。'.encode('utf8'), 8)
            else:
                state['active'] = False
                if state['panel']:
                    try:
                        state['panel'].removeFromParent()
                    except RuntimeError:
                        pass
                state['panel'], state['root'] = None, None
                login()

    def tick():
        if not state['active']:
            return
        try:
            root = getattr(getattr(moba.g_ui_mgr, 'cur_ui', None), 'widget', None)
            if root is not None:
                if root is not state['root']:
                    state['root'] = root
                    layer = widgets.panel(root, 0, 0, 1920, 1080, (18, 27, 42))
                    size = root.getContentSize()
                    layer.setScaleX(size.width / 1920.)
                    layer.setScaleY(size.height / 1080.)
                    layer.setLocalZOrder(30000)
                    state['panel'] = layer
                    widgets.label(layer, u'游戏资源下载', 960, 790, 54)
                    widgets.label(layer, u'首次下载完成后即可登录；中断后可继续下载', 960, 700, 30)
                    state['status'] = widgets.label(layer, '', 960, 570, 34)
                    state['detail'] = widgets.label(layer, '', 960, 510, 26)
                    widgets.panel(layer, 310, 430, 1300, 18, (52, 63, 78))
                    state['bar'] = widgets.panel(layer, 310, 430, 1, 18, (72, 169, 225))
                    button = widgets.button(layer, '', 680, 270, 560, action)
                    state['button_label'] = widgets.label(button, '', 280, 33, 28)
                labels = {'checking': u'正在检查已有资源', 'waiting': u'资源准备就绪，点击开始下载',
                          'downloading': u'正在下载资源', 'paused': u'已暂停，下载进度已保存',
                          'error': u'下载未完成，请检查网络后重试', 'complete': u'资源校验完成'}
                state['status'].setString(widgets.text(labels[controller.phase]))
                detail = u'%.1f / %.1f MB   %.1f%%' % (controller.done / 1000000., controller.total / 1000000., 100. * controller.done / max(1, controller.total))
                if controller.phase == 'complete' and controller.changed:
                    detail = u'请完全退出并重新打开游戏，使新资源生效'
                state['detail'].setString(widgets.text(detail))
                state['bar'].setContentSize(cc.Size(max(1, 1300. * controller.done / max(1, controller.total)), 18))
                caption = {'checking': u'检查中…', 'waiting': u'开始下载', 'downloading': u'暂停下载',
                           'paused': u'继续下载', 'error': u'重试并续传', 'complete': u'进入账号登录'}[controller.phase]
                if controller.phase == 'complete' and controller.changed:
                    caption = u'下载完成，请重启游戏'
                state['button_label'].setString(widgets.text(caption))
                if controller.phase != state['last']:
                    print('[RESOURCE_DOWNLOAD_STATE] ' + controller.phase)
                    state['last'] = controller.phase
                if controller.phase == 'complete' and not controller.changed:
                    action()
                    return
        except Exception:
            import traceback
            print('[RESOURCE_DOWNLOAD_UI_ERROR] ' + traceback.format_exc())
            state['root'], state['panel'] = None, None
        moba.callback(.25, tick)
    return gate
