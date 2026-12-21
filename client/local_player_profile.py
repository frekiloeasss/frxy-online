# coding: utf-8
"""Phone-owned player identity. Python 2.7 compatible, with no network writes."""
import binascii
import json
import os
import unicodedata

PATH = '/data/data/com.netease.frxy/files/local_profile/player.json'
UI = None
try:
    text_type = unicode
except NameError:
    text_type = str


class ProfileError(ValueError):
    pass


def nickname(value):
    if isinstance(value, bytes):
        try:
            value = value.decode('utf8')
        except UnicodeError:
            raise ProfileError('nickname')
    if not isinstance(value, text_type):
        raise ProfileError('nickname')
    value = unicodedata.normalize('NFC', value.strip())
    if not 1 <= len(value) <= 16 or any(unicodedata.category(c).startswith('C') for c in value):
        raise ProfileError('nickname')
    return value


class Store(object):
    def __init__(self, path=PATH):
        self.path = path

    def read(self):
        try:
            with open(self.path, 'rb') as stream:
                raw = stream.read(65537)
            if len(raw) > 65536:
                raise ProfileError('corrupt')
            value = json.loads(raw)
            if not isinstance(value, dict) or value.get('version') != 1:
                raise ProfileError('corrupt')
            identifier = value.get('player_id')
            if (not isinstance(identifier, text_type) or len(identifier) != 32
                    or any(c not in '0123456789abcdef' for c in identifier)):
                raise ProfileError('corrupt')
            value['nickname'] = nickname(value['nickname'])
            return value
        except (ValueError, TypeError, KeyError, UnicodeError):
            raise ProfileError('corrupt')

    def write(self, value):
        data = json.dumps(value, ensure_ascii=True, separators=(',', ':')).encode('ascii')
        if len(data) > 65536:
            raise ProfileError('size')
        directory = os.path.dirname(self.path)
        if not os.path.isdir(directory):
            os.makedirs(directory, 0o700)
        temporary = self.path + '.tmp'
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            with os.fdopen(descriptor, 'wb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            getattr(os, 'replace', os.rename)(temporary, self.path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return value

    def ensure(self, initial_name=u'本地玩家'):
        if os.path.exists(self.path):
            # Never replace a damaged player save with a new identity silently.
            return self.read()
        try:
            initial_name = nickname(initial_name)
        except ProfileError:
            initial_name = u'本地玩家'
        value = dict(version=1, player_id=binascii.hexlify(os.urandom(16)).decode('ascii'),
                     nickname=initial_name)
        return self.write(value)

    def rename(self, value):
        name = nickname(value)
        profile = self.read()
        profile['nickname'] = name
        # Preserve the stable identity and any future save fields.
        return self.write(profile)


def public_identity(profile):
    """Identity payload for the future phone-hosted LAN handshake, not account auth."""
    return dict(player_id=profile['player_id'], nickname=profile['nickname'])


def apply_to_avatar(avatar, profile):
    # Only the display name is overridden; authenticated account/entity IDs stay intact.
    name = profile['nickname'].encode('utf8')
    if getattr(avatar, 'name', None) != name:
        avatar.name = name


class ProfileUI(object):
    def __init__(self):
        self.store = Store()
        self.canvas = self.dialog = None
        self.profile = None
        self.error = False
        self.tick()

    def close(self):
        if self.dialog is not None:
            try:
                self.dialog.removeFromParent()
            except (RuntimeError, ReferenceError):
                pass
        self.dialog = None

    def open(self):
        import local_room_ui as w
        import local_virtual_network as network
        network.UI.close()
        self.close()
        box = w.panel(self.canvas, 330, 260, 1260, 560, (22, 31, 47))
        box.setLocalZOrder(30)
        self.dialog = box
        w.label(box, u'本地资料', 630, 485, 42)
        w.label(box, u'昵称（1～16 个字符）', 630, 405, 30)
        self.input = w.field(box, u'输入昵称', 180, 300, 900)
        if self.profile:
            self.input.setString(w.text(self.profile['nickname']))
        w.label(box, u'昵称保存在当前手机，重启后自动恢复。', 630, 245, 27)
        tip = u'不修改电脑端账号；现有服务器房间仍使用账号昵称。'
        if self.error:
            tip = u'本地资料读取失败，原存档已保留，请检查后重试。'
        self.notice = w.label(box, tip, 630, 190, 24)
        w.button(box, u'保存昵称', 190, 75, 360, self.commit)
        w.button(box, u'关闭', 710, 75, 360, self.close)

    def commit(self):
        import moba
        import local_room_ui as w
        try:
            self.profile = self.store.rename(self.input.getString())
        except ProfileError as error:
            tip = (u'请输入 1～16 个字符，不包含控制字符。' if str(error) == 'nickname'
                   else u'本地资料异常，未覆盖原存档。')
            self.notice.setString(w.text(tip))
            return
        except (IOError, OSError):
            self.notice.setString(w.text(u'保存失败，请检查手机存储空间后重试。'))
            return
        apply_to_avatar(moba.avatar, self.profile)
        moba._local_player_profile = public_identity(self.profile)
        self.notice.setString(w.text(u'昵称已保存到当前手机，重启后仍会保留。'))
        print('[LOCAL_PLAYER_PROFILE_SAVED]')

    def tick(self):
        import moba
        import local_virtual_network as network
        try:
            avatar = getattr(moba, 'avatar', None)
            if avatar:
                if self.profile is None:
                    self.profile = self.store.ensure(getattr(avatar, 'name', u'本地玩家'))
                apply_to_avatar(avatar, self.profile)
                moba._local_player_profile = public_identity(self.profile)
            self.error = False
        except (IOError, OSError, ProfileError):
            if not self.error:
                print('[LOCAL_PLAYER_PROFILE_READ_ERROR]')
            self.error = True
        try:
            canvas = getattr(network.UI, 'canvas', None)
            if canvas is not self.canvas:
                self.close()
                self.canvas = canvas
        except (RuntimeError, ReferenceError):
            self.canvas = self.dialog = None
        moba.callback(.5, self.tick)


def enable():
    global UI
    if UI is not None:
        return
    import local_virtual_network as network
    original = network.SettingsUI.open
    def open_network(settings):
        if UI:
            UI.close()
        return original(settings)
    network.SettingsUI.open = open_network
    UI = ProfileUI()
