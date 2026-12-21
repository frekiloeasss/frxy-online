import sys, types
_embedded = types.ModuleType('local_battle_sync')
sys.modules['local_battle_sync'] = _embedded
exec(compile(__frxy_source__('client_battle_sync.py'), 'client_battle_sync.py', 'exec'), _embedded.__dict__)
_embedded = types.ModuleType('local_world_sync')
sys.modules['local_world_sync'] = _embedded
exec(compile(__frxy_source__('client_world_sync.py'), 'client_world_sync.py', 'exec'), _embedded.__dict__)
_embedded = types.ModuleType('local_room_ui')
sys.modules['local_room_ui'] = _embedded
exec(compile(__frxy_source__('client_room_ui.py'), 'client_room_ui.py', 'exec'), _embedded.__dict__)
# Python 2 source executed by the original NeoX interpreter in the emulator.
LOCAL_CLIENT_REVISION = '20260907-sync-lowlatency-r1'
LOCAL_SERVER_IP = '202.104.24.74'

def _local_button_layout_path():
    import os
    avatar = getattr(moba, 'avatar', None)
    if not avatar or not getattr(avatar, 'num_id', 0):
        return None
    root = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents'
    return os.path.join(root, 'local_buttons_%d_%dx%d.json' %
        (avatar.num_id, int(moba.screenSize.width), int(moba.screenSize.height)))

def _local_save_button_layout(layout_id=None, layouts=None):
    import os, json
    path = _local_button_layout_path()
    if not path:
        raise ValueError('No authenticated local player for button layout')
    selected = getattr(moba, '_local_button_default', None)
    if layout_id is not None and layout_id > 0:
        selected = layout_id + 1
    if layouts is None:
        layouts = moba.battle_layouts
    data = {'version': 1, 'default_layout': selected, 'layouts': layouts}
    encoded = json.dumps(data, allow_nan=False).encode('utf8')
    with open(path + '.tmp', 'wb') as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    # Android/Python 2 rename replaces atomically; replace also works in host tests.
    getattr(os, 'replace', os.rename)(path + '.tmp', path)
    moba.battle_layouts = layouts
    moba._local_button_default = selected
    print('[LOCAL_BUTTONS_SAVED] ' + path)

def _local_restore_button_layout(hero_id=None):
    import os, json
    path = _local_button_layout_path()
    if not path or not os.path.isfile(path):
        moba.battle_layouts = {}
        moba._local_button_default = None
        return
    try:
        with open(path, 'rb') as stream:
            data = json.loads(stream.read(262145))
        if data.get('version') != 1 or not isinstance(data.get('layouts'), dict):
            raise ValueError('invalid button layout file')
        layouts = data['layouts']
        layouts['layout2hero'] = {int(k): v for k,v in layouts.get('layout2hero', {}).items()}
        selected = data.get('default_layout')
        # Explicit hero assignments (including the default layout) take priority.
        # A saved custom layout also applies to heroes without an assignment.
        if (hero_id and selected in (2, 3, 4) and
                'layout_%d' % selected in layouts and
                not any(hero_id in heroes for heroes in layouts['layout2hero'].values())):
            layouts['layout2hero'].setdefault(selected, []).append(hero_id)
        moba.battle_layouts = layouts
        moba._local_button_default = selected
        print('[LOCAL_BUTTONS_RESTORED] ' + path)
    except Exception:
        import traceback
        print('[LOCAL_BUTTONS_LOAD_ERROR] ' + traceback.format_exc())

def _local_button_save_error():
    import traceback
    print('[LOCAL_BUTTONS_SAVE_ERROR] ' + traceback.format_exc())
    moba.show_tip(u'\u6309\u952e\u65b9\u6848\u672a\u4fdd\u5b58\uff0c\u8bf7\u91cd\u8bd5'.encode('utf8'), 4)

def _local_refresh_button_layout():
    from client_data import UIData
    from GameSettings import GameSettings
    try:
        hero_id = getattr(getattr(moba, 'player', None), 'hero_id', 0)
        if hero_id:
            _local_restore_button_layout(hero_id)
        moba.g_ui_mgr.receive_msg(UIData.MSG_RESET_SETTING_SIDE)
        moba.g_ui_mgr.receive_msg(UIData.MSG_REFLUSH_SKILL_BTN_ADJUST)
        settings = GameSettings().game_settings
        if 'skill_side_pos' in settings:
            moba.g_ui_mgr.receive_msg(UIData.MSG_SETTING_SIDE, 'skill', settings['skill_side_pos'])
        return True
    except Exception:
        import traceback
        print('[LOCAL_BUTTONS_REFRESH_ERROR] ' + traceback.format_exc())
        return False

def _local_save_editor_layout(ui, layout_name=''):
    import copy
    baseline = layout_name == 'layout_1'
    if not baseline and ui.layout_id not in (1, 2, 3):
        moba.show_tip(u'\u8bf7\u5148\u9009\u62e9\u81ea\u5b9a\u4e49\u65b9\u68481\u30012\u62163'.encode('utf8'), 3)
        return False
    try:
        name = layout_name or 'layout_%d' % (ui.layout_id + 1)
        layouts = copy.deepcopy(moba.battle_layouts)
        layout = layouts.setdefault(name, {})
        for model in (list(ui.models.values()) + ui.tip_models +
                      ui.skill_models + ui.special_skill_models):
            model.export_data(layout)
        # Commit locally before clearing dirty state or reporting success. This
        # must not depend on the official save_battle_button RPC or its reply.
        _local_save_button_layout(None if baseline else ui.layout_id, layouts)
    except Exception:
        _local_button_save_error()
        return False
    ui.layout_changed = False
    refreshed = _local_refresh_button_layout()
    if not baseline:
        message = (u'\u6309\u952e\u65b9\u6848\u5df2\u4fdd\u5b58\u5230\u672c\u673a' if refreshed else
                   u'\u6309\u952e\u65b9\u6848\u5df2\u4fdd\u5b58\uff0c\u91cd\u65b0\u8fdb\u5165\u6218\u6597\u540e\u751f\u6548')
        moba.show_tip(message.encode('utf8'), 3)
    print('[LOCAL_BUTTON_EDITOR_SAVED] ' + repr((ui.layout_id, name, baseline)))
    return True

def _local_assign_button_heroes(ui, multi_hero_list):
    import copy
    try:
        layouts = copy.deepcopy(moba.battle_layouts)
        assignments = layouts.setdefault('layout2hero', {})
        chosen = set(multi_hero_list)
        for index in range(1, 5):
            if index in assignments and index != ui.layout_id + 1:
                assignments[index] = sorted(set(assignments[index]) - chosen)
        assignments[ui.layout_id + 1] = sorted(chosen)
        _local_save_button_layout(layouts=layouts)
    except Exception:
        _local_button_save_error()
        return False
    _local_refresh_button_layout()
    return True

def _local_rename_button_layout(model, new_name):
    import copy
    if model.layout_id not in (1, 2, 3) or not new_name.strip() or len(new_name) >= 50:
        moba.show_tip(u'\u65b9\u6848\u540d\u4e0d\u5408\u6cd5\uff0c\u8bf7\u91cd\u65b0\u8f93\u5165'.encode('utf8'), 3)
        return False
    try:
        layouts = copy.deepcopy(moba.battle_layouts)
        if model.layout_name not in layouts:
            layouts[model.layout_name] = copy.deepcopy(layouts.get('layout_1', {}))
        layouts[model.layout_name]['name'] = new_name
        _local_save_button_layout(layouts=layouts)
    except Exception:
        _local_button_save_error()
        return False
    _local_refresh_button_layout()
    return True

def _local_install_button_saving():
    from client_data.ui_templates.ViewModels.settings.BattleSettingLayoutViewModel import BattleSettingLayoutViewModel
    from client_data.ui_templates.ViewModels.settings.SettingContentOperationLayoutViewModel import CustomiseModel
    original_save = BattleSettingLayoutViewModel.save_layout
    original_assign = BattleSettingLayoutViewModel.choose_hero_change_cb
    original_rename = CustomiseModel.rename_callback
    BattleSettingLayoutViewModel.save_layout = _local_save_editor_layout
    BattleSettingLayoutViewModel.choose_hero_change_cb = _local_assign_button_heroes
    CustomiseModel.rename_callback = _local_rename_button_layout
    def cleanup():
        BattleSettingLayoutViewModel.save_layout = original_save
        BattleSettingLayoutViewModel.choose_hero_change_cb = original_assign
        CustomiseModel.rename_callback = original_rename
    return cleanup
def _local_server_ip():
    # Packaged endpoint also supersedes saved addresses from older releases.
    return LOCAL_SERVER_IP

def _local_skin_properties(values):
    from common.classutils import CustomMapType, CustomListType
    def map_key(key):
        if isinstance(key,basestring) and key.isdigit():
            return int(key)
        # The native area_map API requires byte-string keys for named fields.
        return key.encode('utf8') if isinstance(key,unicode) else key
    def numeric_keys(value):
        if isinstance(value, dict):
            return CustomMapType({map_key(k):numeric_keys(v) for k,v in value.iteritems()})
        if isinstance(value, list):
            return CustomListType([numeric_keys(v) for v in value])
        return value
    for name in ('fashions','hero_dress_map','hero_fashion_acquire_time'):
        if name in values:
            values[name] = numeric_keys(values[name])
    return values

def _local_initialize_gold(hero):
    # Called only while creating the local player's new battle entity, before
    # teleport/loading and passive income. Never refill a spent wallet.
    if (not moba.combatLocal or not moba.combatOffline or
            moba.server_mode not in (6, 123) or
            getattr(hero, '_local_starting_gold_checked', False)):
        return
    hero._local_starting_gold_checked = True
    if hero.gold != 0 or hero.total_gold != 0:
        return
    hero.gold = 300
    hero.total_gold = 300
    hero.gold_by_source['init'] = hero.gold_by_source.get('init', 0) + 300
    print('[LOCAL_STARTING_GOLD] gold=300 total_gold=300')

def _local_login_directory():
    # Android's application sandbox, never the shared Documents/resource folder.
    return '/data/data/com.netease.frxy/files/local_login'

def _local_login_memory_path():
    import os, hashlib
    server = _local_server_ip().encode('ascii')
    return os.path.join(_local_login_directory(),
        'account_' + hashlib.sha256(server).hexdigest()[:24] + '.json')

def _local_login_private_write(path, data):
    import os
    root = _local_login_directory()
    if not os.path.isdir(root):
        os.makedirs(root, 0o700)
    os.chmod(root, 0o700)
    temporary = path + '.tmp'
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'wb') as stream:
        os.chmod(temporary, 0o600)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    getattr(os, 'replace', os.rename)(temporary, path)

def _local_login_key(create=False):
    import os
    path = os.path.join(_local_login_directory(), 'device.key')
    if not os.path.isfile(path):
        if not create:
            raise ValueError('Login key unavailable')
        _local_login_private_write(path, os.urandom(64))
    with open(path, 'rb') as stream:
        key = stream.read(65)
    if len(key) != 64:
        raise ValueError('Invalid login key')
    return key

def _local_login_tag(key, payload):
    import hmac, hashlib
    context = b'FRXY-LOGIN-1\0' + _local_server_ip().encode('ascii') + b'\0'
    return hmac.new(key[32:], context + payload, hashlib.sha256).digest()

def _local_clear_saved_login():
    import json
    try:
        _local_login_private_write(_local_login_memory_path(),
            json.dumps({'version': 1, 'remember': False}).encode('ascii'))
        print('[LOCAL_LOGIN_MEMORY_CLEARED]')
        return True
    except Exception:
        print('[LOCAL_LOGIN_MEMORY_WRITE_ERROR]')
        return False

def _local_save_login_credentials(username, password):
    import os, json, base64
    # AES-256-CBC with encrypt-then-HMAC-SHA256 and separate random keys.
    # The device key stays inside this app's private, owner-only directory.
    try:
        from Crypto.Cipher import AES
        if not username or not password:
            raise ValueError('Empty login')
        key = _local_login_key(create=True)
        plaintext = json.dumps({'username': username, 'password': password}).encode('utf8')
        if len(plaintext) > 4096:
            raise ValueError('Login too large')
        padding = 16 - len(plaintext) % 16
        plaintext += bytes(bytearray([padding])) * padding
        iv = os.urandom(16)
        payload = iv + AES.new(key[:32], AES.MODE_CBC, iv).encrypt(plaintext)
        saved = {'version': 1, 'remember': True,
                 'payload': base64.b64encode(payload).decode('ascii'),
                 'tag': base64.b64encode(_local_login_tag(key, payload)).decode('ascii')}
        _local_login_private_write(_local_login_memory_path(), json.dumps(saved).encode('ascii'))
        print('[LOCAL_LOGIN_MEMORY_SAVED]')
        return True
    except Exception:
        # Never put input values, crypto buffers, or exception details in logs.
        print('[LOCAL_LOGIN_MEMORY_WRITE_ERROR]')
        return False

def _local_load_saved_login():
    import os, json, base64
    empty = {'remember': True, 'username': '', 'password': ''}
    path = _local_login_memory_path()
    if not os.path.isfile(path):
        return empty
    try:
        from Crypto.Cipher import AES
        with open(path, 'rb') as stream:
            saved = json.loads(stream.read(16385))
        if saved.get('version') != 1 or not isinstance(saved.get('remember'), bool):
            raise ValueError('Invalid login memory')
        if not saved['remember']:
            empty['remember'] = False
            return empty
        key = _local_login_key()
        payload = base64.b64decode(saved['payload'])
        received = base64.b64decode(saved['tag'])
        expected = _local_login_tag(key, payload)
        if len(received) != len(expected):
            raise ValueError('Invalid authentication tag')
        different = 0
        for left, right in zip(bytearray(received), bytearray(expected)):
            different |= left ^ right
        if different or len(payload) < 32 or len(payload) > 8192 or len(payload) % 16:
            raise ValueError('Invalid encrypted login')
        plaintext = AES.new(key[:32], AES.MODE_CBC, payload[:16]).decrypt(payload[16:])
        padding = bytearray(plaintext)[-1]
        if padding < 1 or padding > 16 or plaintext[-padding:] != bytes(bytearray([padding])) * padding:
            raise ValueError('Invalid padding')
        value = json.loads(plaintext[:-padding].decode('utf8'))
        if not all(isinstance(value.get(k), (str, unicode)) and value[k]
                   for k in ('username', 'password')):
            raise ValueError('Invalid saved login')
        return {'remember': True, 'username': value['username'], 'password': value['password']}
    except Exception:
        print('[LOCAL_LOGIN_MEMORY_LOAD_ERROR]')
        return empty

def _local_prepare_login_memory(ui):
    from cocosui import cc, ccui
    saved = _local_load_saved_login()
    ui._local_remember_login = saved['remember']
    def utf8(value):
        return value.encode('utf8') if isinstance(value, unicode) else value
    ui.name_text_field.setString(utf8(saved['username']))
    ui.password_input.setString(utf8(saved['password']))
    print('[LOCAL_LOGIN_PREFILL] restored=' + str(int(bool(saved['password']))))
    # Attach to the same panel as the password field; derive placement from it.
    parent = ui.password_input.getParent()
    position = ui.password_input.getPosition()
    row = ccui.Layout.create()
    row.setContentSize(cc.Size(600, 48))
    row.setPosition(cc.Vec2(position.x, position.y - 94))
    parent.addChild(row)
    row.setLocalZOrder(100)
    def text_button(value, x, width, callback):
        hit = ccui.Layout.create()
        hit.setContentSize(cc.Size(width, 48))
        hit.setPosition(cc.Vec2(x, 0))
        hit.setTouchEnabled(True)
        row.addChild(hit)
        label = ccui.Text.create(utf8(value), '', 24)
        label.setTextColor(cc.Color4B(40, 60, 85, 255))
        label.setPosition(cc.Vec2(width / 2, 24))
        hit.addChild(label)
        def touched(sender, event):
            if event == ccui.WIDGET_TOUCHEVENTTYPE_ENDED and not getattr(ui, '_local_busy', False):
                callback()
        hit.addTouchEventListener(touched)
        return label
    def update():
        mark = u'[\u2713] ' if ui._local_remember_login else u'[ ] '
        remember_label.setString(utf8(mark + u'\u8bb0\u4f4f\u8d26\u53f7\u5bc6\u7801'))
    def toggle():
        if ui._local_remember_login and not _local_clear_saved_login():
            ui.show_tip(utf8(u'\u6e05\u9664\u5931\u8d25\uff0c\u8bf7\u91cd\u8bd5'), 3)
            return
        ui._local_remember_login = not ui._local_remember_login
        update()
    def clear():
        if _local_clear_saved_login():
            ui._local_remember_login = False
            ui.name_text_field.setString('')
            ui.password_input.setString('')
            update()
            ui.show_tip(utf8(u'\u5df2\u6e05\u9664\u4fdd\u5b58\u7684\u8d26\u53f7\u5bc6\u7801'), 3)
        else:
            ui.show_tip(utf8(u'\u6e05\u9664\u5931\u8d25\uff0c\u8bf7\u91cd\u8bd5'), 3)
    remember_label = text_button(u'', 0, 335, toggle)
    text_button(u'\u6e05\u9664\u5df2\u4fdd\u5b58', 365, 230, clear)
    update()

def _configure_local_login():
    import os
    root = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/'
    # This APK always uses local account login.
    # Installed before channel initialization, not after the SDK dialog opens.
    # Admission remains exclusively the gateway's authenticated one-use ticket.
    def local_login(manager, *args, **kwargs):
        print('[LOCAL_LOGIN] local account input')
        if not os.path.isfile(root + 'local_game_ticket') and not moba.avatar:
            _open_local_login()
    def local_switch(manager, *args, **kwargs):
        moba.show_tip(u'\u8bf7\u5728\u672c\u5730\u767b\u5f55\u9875\u5207\u6362\u8d26\u53f7\u5e76\u91cd\u65b0\u542f\u52a8\u6e38\u620f', 5)
    ServerManager.first_login = local_login
    ServerManager.login = local_login
    ServerManager.switch_account = local_switch
    ServerManager.sdk_logout = local_switch
    ServerManager.on_login_done = lambda *args, **kwargs: None
    ServerManager.has_btn_center = lambda *args, **kwargs: False
    print('[LOCAL_LOGIN_CONFIGURED] local accounts only')
_configure_local_login()

def _open_local_login():
    from common_script import const
    from ui.LoginPopUI import LoginPopUI
    from cocosui import ccui
    def submit(ui, button, event):
        if event != ccui.WIDGET_TOUCHEVENTTYPE_ENDED or getattr(ui, '_local_busy', False):
            return
        username = ui.name_text_field.getString().strip()
        password = ui.password_input.getString()
        remember = getattr(ui, '_local_remember_login', True)
        if not username or not password:
            ui.show_tip(u'\u8bf7\u8f93\u5165\u8d26\u53f7\u548c\u5bc6\u7801'.encode('utf-8'), 3)
            return
        ui._local_busy = True
        ui.btn_ok.setEnabled(False)
        ui.btn_cancel.setEnabled(False)
        result = []
        def authenticate():
            import urllib2, cookielib, json
            try:
                jar = cookielib.CookieJar()
                opener = urllib2.build_opener(urllib2.HTTPCookieProcessor(jar))
                def post(path, data):
                    request = urllib2.Request('http://' + _local_server_ip() + ':18765' + path,
                        json.dumps(data), {'Content-Type': 'application/json'})
                    response = opener.open(request, timeout=5)
                    try:
                        return json.loads(response.read(8192))
                    finally:
                        response.close()
                post('/api/login', {'username': username, 'password': password})
                ticket = post('/api/game/ticket', {})['ticket']
                cookie = next(c.value for c in jar if c.name == 'local_session')
                saved = (_local_save_login_credentials(username, password) if remember else
                         _local_clear_saved_login())
                result.append((True, (ticket, cookie, saved)))
            except urllib2.HTTPError as error:
                result.append((False, 'credentials' if error.code == 401 else 'server'))
                error.close()
            except Exception:
                result.append((False, 'connection'))
        import thread
        thread.start_new_thread(authenticate, ())
        def finish():
            if not result:
                moba.callback(0.1, finish)
                return
            ok, value = result[0]
            ui._local_busy = False
            ui.btn_ok.setEnabled(True)
            ui.btn_cancel.setEnabled(True)
            if not ok:
                message = (u'\u8d26\u53f7\u6216\u5bc6\u7801\u9519\u8bef' if value == 'credentials' else
                    u'\u672c\u5730\u670d\u52a1\u8fde\u63a5\u5931\u8d25\uff0c\u8bf7\u786e\u8ba4\u7535\u8111\u670d\u52a1\u5df2\u542f\u52a8')
                ui.show_tip(message.encode('utf-8'), 4)
                return
            print('[LOCAL_PASSWORD_LOGIN_OK]')
            ui.password_input.setString('')
            if not value[2]:
                ui.show_tip(u'\u767b\u5f55\u6210\u529f\uff0c\u8d26\u53f7\u5bc6\u7801\u672a\u4fdd\u5b58\uff0c\u8bf7\u91cd\u8bd5'.encode('utf8'), 4)
            moba._local_room_auth = {'url': 'http://' + _local_server_ip() + ':18765',
                                     'session': value[1]}
            _local_inspect(value[0])
        moba.callback(0.1, finish)
    def cancel(ui, button, event):
        if event == ccui.WIDGET_TOUCHEVENTTYPE_ENDED and not getattr(ui, '_local_busy', False):
            ui.password_input.setString('')
            moba.g_game_ctrl.translate_to(const.HSM_STATE_ID_LOGIN)
    LoginPopUI.on_press_ok = submit
    LoginPopUI.on_press_cancel = cancel
    def prepare(ui):
        ui.name_text_field.setPlaceHolder(u'\u8f93\u5165\u672c\u5730\u8d26\u53f7'.encode('utf-8'))
        ui.password_input.setPasswordEnabled(True)
        ui.password_input.setPlaceHolder(u'\u8f93\u5165\u5bc6\u7801'.encode('utf-8'))
        _local_prepare_login_memory(ui)
        def labels(node):
            if hasattr(node, 'getString') and node.getString() == u'\u521b\u5efa\u8d26\u53f7'.encode('utf-8'):
                node.setString(u'\u672c\u5730\u8d26\u53f7\u767b\u5f55'.encode('utf-8'))
            for child in node.getChildren():
                labels(child)
        labels(ui.widget)
    if not hasattr(LoginPopUI, '_local_original_init'):
        LoginPopUI._local_original_init = LoginPopUI.__init__
        def initialize(ui):
            LoginPopUI._local_original_init(ui)
            try:
                prepare(ui)
            except Exception:
                import traceback
                print('[LOCAL_LOGIN_UI_ERROR] ' + traceback.format_exc())
        LoginPopUI.__init__ = initialize
    moba.g_game_ctrl.translate_to(const.HSM_STATE_ID_LOGIN_POP)

def _local_inspect(admission_ticket=None):
    try:
        import os
        marker = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/local_entity_test'
        if admission_ticket is None:
            if not os.path.isfile(marker):
                return
            os.remove(marker)
            ticket_path = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/local_game_ticket'
            with open(ticket_path, 'rb') as ticket_file:
                login_ticket = ticket_file.read(128).strip()
            os.remove(ticket_path)
        else:
            login_ticket = str(admission_ticket)
        if len(login_ticket) != 32:
            raise ValueError('A local account login ticket is required')
        moba._local_hero_restore_pending = True
        import sys
        original_excepthook = sys.excepthook
        def local_excepthook(typ, value, tb):
            import traceback
            print('[LOCAL_TRACEBACK] ' + ''.join(traceback.format_exception(typ, value, tb)))
            return original_excepthook(typ, value, tb)
        sys.excepthook = local_excepthook
        original_callback = moba.callback
        def diagnostic_callback(delay, func, *args, **kwargs):
            def run(*a, **k):
                try:
                    return func(*a, **k)
                except Exception:
                    import traceback
                    print('[CALLBACK_ERROR] ' + traceback.format_exc())
                    raise
            return original_callback(delay, run, *args, **kwargs)
        moba.callback = diagnostic_callback
        from system.game_controller.GameController import HomeState
        original_home_enter = HomeState.enter
        def home_enter(state, *args, **kwargs):
            try:
                return original_home_enter(state, *args, **kwargs)
            except Exception:
                import traceback
                print('[HOME_ENTER_ERROR] ' + traceback.format_exc())
                raise
        HomeState.enter = home_enter
        from client_data.ui_templates.ViewModels.battle.BattleModeListViewModel import BattleModeListViewModel
        from common_script.consts.const_combat import BattleMode
        original_training_entry = BattleModeListViewModel.click_battle
        def local_training_entry(ui, model):
            server_mode = model.battle_mode
            if server_mode not in (BattleMode.BATTLEMODE_TRAINING,
                                   BattleMode.BATTLEMODE_NORMAL_AI_FIGHT):
                return original_training_entry(ui, model)
            # These authenticated local modes run in the original offline engine;
            # official matchmaking status is not needed to start this mode.
            if not moba.avatar or moba.combatLocal:
                return
            moba.from_home_match_or_training = 1
            print('[LOCAL_MAIN_TRAINING_ENTRY] ' + str(server_mode))
            if server_mode == BattleMode.BATTLEMODE_NORMAL_AI_FIGHT:
                # Build both teams before selecting: the original offline
                # roster builder supplies the other nine AI avatars.
                moba.avatar.init_local_battle(server_mode,
                    match_data={'skip_match': False, 'fake_match_time': 1.0})
            else:
                moba.avatar.init_local_battle(server_mode)
        BattleModeListViewModel.click_battle = local_training_entry
        from ui.ViewModelImpl.hero_select_ui.HeroSelectUIViewModelImpl import HeroSelectUIViewModelImpl
        original_choose_rune = HeroSelectUIViewModelImpl.choose_use_rune
        def local_choose_rune(ui, rune_info):
            if not (moba.combatLocal and moba.server_mode == BattleMode.BATTLEMODE_NORMAL_AI_FIGHT):
                return original_choose_rune(ui, rune_info)
            # Offline accounts may have no saved six-field custom equipment
            # plan. Use the resolved rune selection without indexing that plan.
            from common_data import rune_data
            ui.rune_info = rune_info
            ui.rune_icon = 'v2/common/img/img_empty.png'
            for rune_id in (rune_info or {}):
                if rune_id % 10 == 4:
                    ui.rune_icon = rune_data.data.get(rune_id, {}).get('icon_path', ui.rune_icon)
            moba.rune_info = rune_info or {}
        HeroSelectUIViewModelImpl.choose_use_rune = local_choose_rune
        from ui.common import HeroInteractiveController as hero_module
        from helper import FashionTool
        def local_resources(hero):
            high = FashionTool.gen_model_path(hero, 0, is_high_model=True)
            low = FashionTool.gen_model_path(hero, 0, is_high_model=False)
            return {'id':hero, 'high_path':high, 'high_model':bool(hero_module.C_file.find_res_file(high,'')),
                    'low_path':low, 'low_model':bool(hero_module.C_file.find_res_file(low,''))}
        def audit_resources():
            import json
            from common_data import mall_hero_data_h52
            rows = []
            for hero in sorted(set(v['hero_id'] for v in mall_hero_data_h52.data.itervalues())):
                try:
                    rows.append(local_resources(hero))
                except Exception as error:
                    rows.append({'id':hero,'error':str(error)})
            root = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/'
            with open(root+'local_resource_audit.json','wb') as output:
                output.write(json.dumps(rows))
            for hero in [19,35,40]:
                res = local_resources(hero)
                if res['low_model']:
                    with open(root+'local_model_%s.gim'%hero,'wb') as output:
                        output.write(str(hero_module.C_file.get_res_file(res['low_path'],'')))
            print('[LOCAL_RESOURCE_AUDIT] ' + str(len(rows)))
        def audit_loaded_models():
            import json, world
            from common_data import mall_hero_data_h52
            queue = sorted(set(v['hero_id'] for v in mall_hero_data_h52.data.itervalues()))
            rows = []
            def step():
                if not queue:
                    with open('/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/local_model_audit.json','wb') as output:
                        output.write(json.dumps(rows))
                    print('[LOCAL_MODEL_AUDIT_DONE] ' + str(len(rows)))
                    return
                hero = queue.pop(0)
                row = local_resources(hero)
                model = None
                try:
                    if row['low_model']:
                        model = world.model(row['low_path'],moba.main_city_scene.scene)
                        model.visible = False
                        row['animations'] = list(model.get_anim_names())
                        row['materials'] = repr(model.all_materials)
                        row['material_api'] = [n for n in dir(model.all_materials) if not n.startswith('_')]
                        row['material_count'] = model.all_materials.count
                        if model.all_materials.count:
                            row['single_material_api'] = [n for n in dir(model.all_materials.get_at(0)) if not n.startswith('_')]
                        row['material_data'] = repr(model.get_material_group_data())
                        row['texture_slots'] = []
                        for mi in range(model.all_materials.count):
                            mat = model.all_materials.get_at(mi)
                            slot = {'technique':str(mat.get_technique_name())}
                            for key in ['DiffuseTexture','DiffuseMap','diffuseMap','BaseMap','_MainTex','texDiffuse','g_DiffuseTexture']:
                                try:
                                    texture = mat.get_texture(key)
                                    if texture:
                                        slot[key] = repr(texture)
                                except Exception:
                                    pass
                            row['texture_slots'].append(slot)
                        import re
                        refs = set()
                        row['sidecars'] = []
                        for ext in ['.mtg','.mtl','.gis']:
                            path = row['low_path'][:-4]+ext
                            if hero_module.C_file.find_res_file(path,''):
                                row['sidecars'].append(path)
                                raw = str(hero_module.C_file.get_res_file(path,''))
                                if ext == '.mtg':
                                    row['material_source'] = raw
                                    row['bound_textures'] = []
                                    for key,path_value in re.findall(r'<(\w+)\s+Value\s*=\s*"([^"\r\n]+\.(?:bmp|dds|tga|png|pvr|ktx|astc))"',raw,re.I):
                                        for mi in range(model.all_materials.count):
                                            tex = model.all_materials.get_at(mi).get_texture(key)
                                            row['bound_textures'].append({'slot':key,'material':mi,'path':path_value.replace('\\','/'),'bound':bool(tex),'texture':repr(tex)})
                                refs.update(p.replace('\\','/') for p in re.findall(r'[A-Za-z0-9_./\\-]+\.(?:bmp|dds|tga|png|pvr|ktx|astc)',raw,re.I))
                        row['texture_files'] = [{'path':p,'exists':bool(hero_module.C_file.find_res_file(p,''))} for p in sorted(refs)]
                        row['loaded'] = True
                except Exception as error:
                    row['error'] = str(error)
                finally:
                    if model:
                        model.destroy()
                rows.append(row)
                moba.callback(0.1,step)
            step()
        def audit_skin_resources():
            import json, world, re
            from common_data import hero_fashions_data_h52, fashion_items_data
            from helper import FashionMgr
            if getattr(moba, '_local_skin_audit_busy', False):
                return
            moba._local_skin_audit_busy = True
            queue = [(hero, item) for hero, items in hero_fashions_data_h52.data.iteritems() for item in items]
            queue.sort(key=lambda pair: (pair[0] not in (19,35,40), pair[0], pair[1]))
            rows = []
            def step():
                if not queue:
                    target = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/local_skin_audit.json'
                    with open(target, 'wb') as stream:
                        stream.write(json.dumps(rows))
                    moba._local_skin_audit_busy = False
                    print('[LOCAL_SKIN_AUDIT_DONE] ' + str(len(rows)))
                    return
                hero, item_id = queue.pop(0)
                record = fashion_items_data.data.get(item_id, {})
                fashion_id = record.get('fashion_id', 0)
                row = {'hero_id':hero, 'item_id':item_id, 'fashion_id':fashion_id, 'name':record.get('name','')}
                model = None
                try:
                    low = FashionMgr.instance().get_fashion_model_path(hero, fashion_id, 'hero')
                    high = FashionMgr.instance().get_fashion_model_path(hero, fashion_id, 'charselect')
                    default = FashionTool.gen_model_path(hero, 0, is_high_model=False)
                    row.update({'low_path':low, 'high_path':high, 'default_path':default,
                                'distinct_model':bool(low and low != default),
                                'low_exists':bool(low and hero_module.C_file.find_res_file(low,'')),
                                'high_exists':bool(high and hero_module.C_file.find_res_file(high,''))})
                    if row['low_exists'] and row['distinct_model']:
                        model = world.model(low, moba.main_city_scene.scene)
                        model.visible = False
                        row['animations'] = list(model.get_anim_names())
                        row['material_count'] = model.all_materials.count
                        row['bound_textures'] = []
                        material = low[:-4] + '.mtg'
                        row['material_path'] = material
                        row['material_exists'] = bool(hero_module.C_file.find_res_file(material,''))
                        if row['material_exists']:
                            raw = str(hero_module.C_file.get_res_file(material,''))
                            for key, value in re.findall(r'<(\w+)\s+Value\s*=\s*"([^"\r\n]+\.(?:bmp|dds|tga|png|pvr|ktx|astc))"',raw,re.I):
                                for mi in range(model.all_materials.count):
                                    texture = model.all_materials.get_at(mi).get_texture(key)
                                    row['bound_textures'].append({'slot':key,'material':mi,'path':value.replace('\\','/'),
                                                                 'bound':bool(texture),'texture':repr(texture)})
                        row['loaded'] = True
                except Exception as error:
                    row['error'] = str(error)
                finally:
                    if model:
                        model.destroy()
                rows.append(row)
                if len(rows) % 50 == 0:
                    print('[LOCAL_SKIN_AUDIT_PROGRESS] ' + str(len(rows)))
                moba.callback(0.05, step)
            step()
        moba.callback(3, audit_resources)
        from helper import FashionMgr
        from client_data.FashionConfig import FashionConfig
        original_fashion_shield = FashionMgr.FashionItem.shield
        def local_fashion_shield(item):
            # Local ownership is authoritative, including offline catalog entries
            # hidden by the original shop's release schedule.
            avatar = moba.avatar
            if (avatar and item.hero_id in avatar.herolist and
                    item.fashion_id in avatar.fashions.get(item.hero_id, {})):
                return False
            return original_fashion_shield.fget(item)
        FashionMgr.FashionItem.shield = property(local_fashion_shield)
        def local_skin_resource_status(hero, fashion):
            model_id = FashionMgr.instance().get_fashion_model_id(fashion)
            status = {'hero_id':hero,'fashion_id':fashion,'model_id':model_id,'missing_model':False}
            if fashion and model_id:
                for tag in ('hero','charselect'):
                    expected = FashionConfig.fashion_model_path % (tag,hero,hero,model_id,hero,model_id)
                    status[tag + '_path'] = expected
                    status[tag + '_exists'] = bool(hero_module.C_file.find_res_file(expected,''))
                status['missing_model'] = not (status['hero_exists'] or status['charselect_exists'])
            return status
        original_model_path = hero_module.HeroModelStruct._get_player_model_path
        def local_model_path(model):
            high = FashionTool.gen_model_path(model.hero_id, model.fashion_id, is_high_model=True)
            low = FashionTool.gen_model_path(model.hero_id, model.fashion_id, is_high_model=False)
            high_exists = bool(hero_module.C_file.find_res_file(high, ''))
            low_exists = bool(hero_module.C_file.find_res_file(low, ''))
            print('[MODEL_RESOURCE] ' + repr((model.hero_id, high, high_exists, low, low_exists)))
            if not high_exists and low_exists:
                print('[MODEL_LOCAL_FALLBACK] ' + low)
                return low
            return original_model_path(model)
        hero_module.HeroModelStruct._get_player_model_path = local_model_path
        from ui.maincity_ui.maincitySceneV2 import maincityScene as LocalCity
        original_hero_list = LocalCity.init_show_hero_list
        original_set_hero = LocalCity.set_hero_id
        def local_hero_list(scene):
            scene.is_recommend_product_open = 0
            original_hero_list(scene)
            # The initial time RPC may not have arrived yet. Avoid indexing an
            # empty rotation list while retaining the authenticated owned assets.
            if not scene.show_hero_list and moba.avatar:
                owned = list(moba.avatar.herolist)
                scene.show_hero_list = [h for h in moba.avatar.favor_hero_list if h in owned] or owned[:1]
        def local_set_hero(scene, *args, **kwargs):
            hero = args[0] if args else kwargs.get('hero_id',0)
            if len(args) < 2 and 'fashion_id' not in kwargs and moba.avatar:
                kwargs['fashion_id'] = moba.avatar.hero_dress_map.get(hero,{}).get('dress_fashion',0)
            if hero and moba.avatar and hero in moba.avatar.herolist:
                res = local_resources(hero)
                if not res['high_model'] and not res['low_model']:
                    moba.show_tip((u'\u672c\u5730\u7f3a\u5c11\u8be5\u82f1\u96c4\u6a21\u578b\uff08%s\uff09\uff0c\u8bf7\u5148\u8865\u5145\u8d44\u6e90' % hero).encode('utf8'), 3)
                    print('[LOCAL_MODEL_MISSING] ' + str(hero))
                    return
            # Model loading itself checks the mounted resources. Returning from
            # another UI must not re-enter the unavailable patch download flow.
            if len(args) < 4:
                kwargs['back_hall'] = True
            result = original_set_hero(scene, *args, **kwargs)
            fashion = args[1] if len(args) >= 2 else kwargs.get('fashion_id',0)
            if hero and fashion:
                status = local_skin_resource_status(hero,fashion)
                if status['missing_model']:
                    import time
                    now = time.time()
                    previous = getattr(moba,'_local_skin_warning',(None,0))
                    if previous[0] != (hero,fashion) or now - previous[1] > 3:
                        moba._local_skin_warning = ((hero,fashion),now)
                        moba.show_tip(u'\u672c\u5730\u7f3a\u5c11\u8be5\u76ae\u80a4\u6a21\u578b\uff0c\u6682\u7528\u9ed8\u8ba4\u5916\u89c2'.encode('utf8'),5)
                        print('[LOCAL_SKIN_MODEL_MISSING] ' + repr(status))
            if (hero and moba.avatar and hero in moba.avatar.herolist and hero != moba.avatar.hero_show_id
                    and not getattr(moba,'_local_hero_restore_pending',False)):
                moba.avatar.server.local_select_hero(hero)
            return result
        LocalCity.init_show_hero_list = local_hero_list
        LocalCity.set_hero_id = local_set_hero
        previous_avatar = moba.avatar
        previous_account = moba.account
        from common.mobilecommon import asiocore
        from common.EntityFactory import EntityFactory
        factory = EntityFactory.instance()
        import entitylist
        entitylist.entity_register(['Account', 'Avatar'])
        for name, klass in entitylist.class_dict.items():
            factory.register_entity(name, klass)
        local_avatar_class = factory.entity_classes['PlayerAvatar']
        cleanup_button_saving = _local_install_button_saving()
        original_dress_can_use = local_avatar_class.check_dress_can_use
        def local_dress_can_use(avatar, hero_id, fashion_id, dress_type, dress_id):
            # Owned local skins must survive the original availability check;
            # otherwise get_hero_wear can issue take_off_dress while entering battle.
            if (dress_type == 0 and hero_id in avatar.herolist and
                    dress_id == fashion_id and fashion_id in avatar.fashions.get(hero_id, {})):
                return True
            return original_dress_can_use(avatar,hero_id,fashion_id,dress_type,dress_id)
        local_avatar_class.check_dress_can_use = local_dress_can_use
        original_create_local_hero = local_avatar_class.create_local_hero
        def local_create_hero(avatar, *args, **kwargs):
            hero = original_create_local_hero(avatar, *args, **kwargs)
            _local_initialize_gold(hero)
            _local_restore_button_layout(hero.hero_id)
            print('[LOCAL_BATTLE_CREATED] ' + repr((LOCAL_CLIENT_REVISION,moba.server_mode,
                hero.hero_id,hero.fashion_id,hero.gold,hero.total_gold)))
            return hero
        local_avatar_class.create_local_hero = local_create_hero
        def local_battle_state():
            player = moba.player if moba.combatLocal else None
            info = {'client_revision':LOCAL_CLIENT_REVISION,'combat_local':bool(moba.combatLocal),
                    'combat_offline':bool(moba.combatOffline),'mode':moba.server_mode}
            if player:
                model = getattr(getattr(player,'visual',None),'model',None)
                status = local_skin_resource_status(player.hero_id,player.fashion_id)
                info.update(hero_id=player.hero_id,fashion_id=player.fashion_id,
                    gold=player.gold,total_gold=player.total_gold,
                    init_gold=player.gold_by_source.get('init',0),
                    starting_gold_checked=getattr(player,'_local_starting_gold_checked',False),
                    actual_model_path=getattr(model,'filename',None),resource_status=status)
            return info
        original_local_battle_start = local_avatar_class.local_battle_start
        def local_battle_start(avatar, *args, **kwargs):
            sync_adapter = getattr(moba, '_local_hero_sync', None)
            if sync_adapter and sync_adapter.running:
                sync_adapter.prepare(avatar)
            result = original_local_battle_start(avatar,*args,**kwargs)
            if avatar.hero and avatar.hero.space:
                def report_loaded(*unused):
                    import json
                    info = local_battle_state()
                    path = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/local_battle_loaded.json'
                    with open(path,'wb') as stream:
                        stream.write(json.dumps(info))
                    status = info.get('resource_status',{})
                    if (status.get('fashion_id') and status.get('model_id') and
                            not status.get('hero_exists')):
                        moba.show_tip(u'\u5df2\u7a7f\u6234\u76ae\u80a4\uff0c\u4f46\u672c\u5730\u7f3a\u5c11\u6218\u6597\u6a21\u578b\uff0c\u6682\u7528\u9ed8\u8ba4\u5916\u89c2'.encode('utf8'),6)
                    print('[LOCAL_BATTLE_LOADED] ' + json.dumps(info))
                avatar.hero.space.register_after_loading_callback(report_loaded)
            return result
        local_avatar_class.local_battle_start = local_battle_start
        print('[ENTITY_CLASSES] ' + repr(sorted(factory.entity_classes.keys())))
        from client.AsioGateClient import AsioGateClient
        class LocalProbe(AsioGateClient):
            def on_server_connected(self):
                self.clientid = login_ticket
                return AsioGateClient.on_server_connected(self)
            def entity_message(self, entityid, md5, index, parameters):
                print('[LOBBY_REPLY] ' + repr(md5))
                if md5 == 'local_skins_sync':
                    from bson import BSON
                    info = BSON(parameters).decode()['__args'][0]
                    if not info['ok']:
                        moba.show_tip(info.get('error',u'\u76ae\u80a4\u4fdd\u5b58\u5931\u8d25').encode('utf8'),3)
                        print('[LOCAL_SKIN_REJECTED]')
                        return
                    for key,value in _local_skin_properties(info['properties']).iteritems():
                        setattr(moba.avatar,key,value)
                    hero, fashion = info['hero_id'], info['fashion_id']
                    if info['source'] == 'put_on_dress':
                        moba.avatar.on_put_on_dress(hero,info['context_fashion'],0,fashion,'',0)
                    else:
                        moba.avatar.on_take_off_dress(hero,info['context_fashion'],0,0,'',0)
                    if moba.main_city_scene and moba.main_city_scene.hero_id == hero:
                        moba.main_city_scene.set_hero_id(hero,fashion,back_hall=True)
                    print('[LOCAL_SKIN_SAVED] ' + repr((hero,fashion)))
                    return
                if md5 == 'local_assets_sync':
                    from bson import BSON
                    info = BSON(parameters).decode()['__args'][0]
                    if not info['ok']:
                        moba.show_tip(info.get('error','Local save failed'),3)
                        return
                    moba.avatar.favor_hero_list = info['favorites']
                    moba.avatar.hero_show_id = info['display_hero']
                    moba.avatar.on_set_favor_hero_list()
                    if info.get('source') == 'set_favor_hero_list':
                        moba.main_city_scene.set_hero_id(info['display_hero'],back_hall=True)
                    print('[LOCAL_ASSETS_SAVED] ' + repr(info))
                    return
                return AsioGateClient.entity_message(self, entityid, md5, index, parameters)
            def destroy(self):
                cleanup_button_saving()
                local_avatar_class.create_local_hero = original_create_local_hero
                local_avatar_class.local_battle_start = original_local_battle_start
                local_avatar_class.check_dress_can_use = original_dress_can_use
                FashionMgr.FashionItem.shield = original_fashion_shield
                moba.callback = original_callback
                sys.excepthook = original_excepthook
                HomeState.enter = original_home_enter
                BattleModeListViewModel.click_battle = original_training_entry
                HeroSelectUIViewModelImpl.choose_use_rune = original_choose_rune
                hero_module.HeroModelStruct._get_player_model_path = original_model_path
                LocalCity.init_show_hero_list = original_hero_list
                LocalCity.set_hero_id = original_set_hero
                for entity in reversed(self.local_entities):
                    if not entity.is_destroyed():
                        entity.destroy()
                self.local_entities = []
                moba.avatar = previous_avatar
                moba.account = previous_account
                print('[GATE_TEST_CLEANUP] test entities released')
                return AsioGateClient.destroy(self)
            def send_elk_log(self, *args, **kwargs):
                pass
            def seed_reply(self, seed):
                print('[SEED_REPLY_DECODED] ' + repr(seed))
                return AsioGateClient.seed_reply(self, seed)
            def session_key_ok(self):
                print('[SESSION_KEY_OK]')
                return AsioGateClient.session_key_ok(self)
            def connect_reply(self, routes, ret_type):
                result = AsioGateClient.connect_reply(self, routes, ret_type)
                print('[GATE_CONNECTED] status=' + self.status)
                return result
            def on_create_entity(self, entity):
                print('[GATE_ENTITY_CREATED] class=' + entity.__class__.__name__ + ' id=' + repr(entity.id))
                result = AsioGateClient.on_create_entity(self, entity)
                def log_rpc(name, args, kwargs):
                    print('[LOBBY_RPC] '+name)
                entity.server.register_getattr_hook(log_rpc)
                return result
            def create_entity(self, *args):
                print('[GATE_CREATE_ARGS] ' + repr(args))
                try:
                    from common.IdManager import IdManager
                    from bson import BSON
                    name, index, eid, info = args
                    entity = factory.create_entity(name, IdManager.bytes2id(eid))
                    if entity is None:
                        raise ValueError('unknown entity type: ' + name)
                    self.local_entities.append(entity)
                    entity.area = asiocore.area(entity.id, entity, len(self.local_entities), (0,0,0), (0,0,0), True)
                    entity.area.set_handler(self)
                    self.on_create_entity(entity)
                    entity.init_from_dict(_local_skin_properties(BSON(info).decode()))
                    from common.EntityManager import EntityManager
                    registered = EntityManager.getentity(entity.id) is entity
                    print('[GATE_ENTITY_INITIALIZED] class=' + entity.__class__.__name__ + ' destroyed=' + str(entity.is_destroyed()) + ' registered=' + str(registered))
                    print('[AREA_BIND_API] ' + repr([key for key in dir(entity.area) if any(word in key for word in ['bind','handler','server','owner','rpc'])]))
                    entity.become_player()
                    if name == 'PlayerAvatar':
                        _local_restore_button_layout()
                    print('[PLAYER_ACTIVATED] ' + name)
                except Exception:
                    import traceback
                    print('[GATE_CREATE_ERROR] ' + traceback.format_exc())
        class Parameters(object):
            ip = _local_server_ip()
            port = 18766
            conn_type = 0
        global _gateway_test
        _gateway_test = LocalProbe(Parameters(), {'protocol':'TCP','enforce_encryption':False})
        _gateway_test.local_entities = []
        _gateway_test.start_game(2)
        def initialize_owned_hero(attempt=0):
            if attempt >= 120:
                return
            if (moba.avatar and moba.main_city_scene and
                    moba.g_game_ctrl.current_state.__class__.__name__ == 'HomeBaseState'):
                # Local admission has no SDK transition-complete signal. Release
                # its wait only after the authenticated native avatar and home exist.
                moba.wait_ui_translat = False
                moba.main_city_scene.is_recommend_product_open = 0
                moba.main_city_scene.init_show_hero_list()
                # Load the selected owned hero through the original local model
                # path; unavailable official promotional models are not selected.
                moba.main_city_scene.set_hero_id(moba.avatar.hero_show_id, back_hall=True)
                moba._local_hero_restore_pending = False
                print('[LOCAL_HERO_READY] ' + repr(list(moba.avatar.herolist)))
                import sys
                auth = getattr(moba, '_local_room_auth', None)
                if auth and 'local_room_ui' in sys.modules:
                    # Resolve authenticated ownership from the profile API, not the displayed nickname.
                    sys.modules['local_room_ui'].install(auth)
                moba.callback(5, report_state)
            else:
                moba.callback(1, lambda: initialize_owned_hero(attempt+1))
        moba.callback(1, initialize_owned_hero)
        def local_test_command():
            import json
            path = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/local_ui_command.json'
            try:
                if os.path.isfile(path):
                    with open(path,'rb') as stream:
                        command = json.load(stream)
                    os.remove(path)
                    if command.get('action') == 'hero' and command.get('id') in moba.avatar.herolist:
                        moba.main_city_scene.set_hero_id(command['id'],back_hall=True)
                    elif command.get('action') == 'training':
                        from common_script.consts.const_combat import BattleMode
                        moba.avatar.init_local_battle(BattleMode.BATTLEMODE_TRAINING)
                    elif command.get('action') == 'state':
                        print('[LOCAL_CURRENT_UI] ' + repr(moba.g_ui_mgr.cur_ui.__class__) + ' combatLocal=' + repr(moba.combatLocal))
                    elif command.get('action') == 'battle_gold_state':
                        player = moba.player if moba.combatLocal else None
                        info = {'combat_local': bool(moba.combatLocal), 'mode': moba.server_mode}
                        if player:
                            info.update(gold=player.gold, total_gold=player.total_gold,
                                init_gold=player.gold_by_source.get('init', 0),
                                starting_gold_checked=getattr(player, '_local_starting_gold_checked', False))
                        with open(path.replace('local_ui_command.json','local_battle_gold_state.json'),'wb') as stream:
                            stream.write(json.dumps(info))
                    elif command.get('action') == 'battle_state':
                        with open(path.replace('local_ui_command.json','local_battle_state.json'),'wb') as stream:
                            stream.write(json.dumps(local_battle_state()))
                    elif command.get('action') == 'net_start':
                        import imp
                        sync_module = imp.load_source('local_battle_sync', path.replace('local_ui_command.json', 'local_battle_sync.py'))
                        with open(path.replace('local_ui_command.json', 'local_battle_sync_config.json'), 'rb') as stream:
                            sync_config = json.load(stream)
                        sync_module.launch(sync_config)
                    elif command.get('action') == 'net_move':
                        sync_adapter = getattr(moba, '_local_hero_sync', None)
                        if sync_adapter and sync_adapter.running:
                            sync_adapter.queue(command['direction'])
                    elif command.get('action') == 'audit':
                        audit_resources()
                        audit_loaded_models()
                    elif command.get('action') == 'skin_audit':
                        audit_skin_resources()
                    elif command.get('action') == 'skin':
                        hero, fashion = int(command['hero_id']), int(command['fashion_id'])
                        moba.avatar.request_put_on_dress(hero,fashion,0,fashion,'')
                    elif command.get('action') == 'skin_state':
                        from common_data import hero_fashions_data_h52
                        items = sorted(set(item for hero,hero_items in hero_fashions_data_h52.data.iteritems()
                                           if hero in moba.avatar.herolist for item in hero_items))
                        owned = {str(item):bool(moba.avatar.has_fashion(item)) for item in items}
                        selectable = set(item.id for hero in moba.avatar.herolist
                                         for item in FashionMgr.instance().get_fashion_items(hero)
                                         if item.can_wear and item.id in items)
                        info = {'fashions':repr(moba.avatar.fashions),'dresses':repr(moba.avatar.hero_dress_map),
                                'hero_id':moba.main_city_scene.hero_id,'fashion_id':moba.main_city_scene.fashion_id,
                                'equipped':{str(hero):moba.avatar.hero_dress_map.get(hero,{}).get('dress_fashion',0) for hero in moba.avatar.herolist},
                                'owned_items':owned,'catalog_count':len(items),'owned_count':sum(owned.values()),
                                'selectable_count':len(selectable),'hidden_or_unwearable_items':sorted(set(items)-selectable),
                                'resource_status':local_skin_resource_status(moba.main_city_scene.hero_id,moba.main_city_scene.fashion_id)}
                        with open(path.replace('local_ui_command.json','local_skin_state.json'),'wb') as stream:
                            stream.write(json.dumps(info))
                    print('[LOCAL_UI_COMMAND] ' + repr(command))
            except Exception:
                import traceback
                print('[LOCAL_UI_COMMAND_ERROR] ' + traceback.format_exc())
            moba.callback(1,local_test_command)
        moba.callback(1,local_test_command)
        def report_state():
            try:
                scene = moba.main_city_scene
                state = moba.g_game_ctrl.current_state
                print('[LOBBY_STATE] ' + repr(state.__class__.__name__) + ' scene=' + repr(scene))
                print('[LOBBY_SCENE_DATA] ' + repr(getattr(scene, '__dict__', {})))
                if scene:
                    import world
                    ctr = scene.hero_interactive_ctr
                    print('[MODEL_CONTROLLER] ' + repr(ctr.__dict__))
                    if ctr.player:
                        print('[MODEL_API] ' + repr([n for n in dir(ctr.player) if any(w in n for w in ['anim','tex','mtg','material'])]))
                    print('[MODEL_STRUCT] ' + repr(getattr(ctr.cur_hero_struct, '__dict__', {})))
                    print('[MODEL_ACTIVE_SCENE] ' + repr(world.get_active_scene()) + ' expected=' + repr(scene.scene))
                print('[LOBBY_AVATAR_DATA] ' + repr([(key, getattr(moba.avatar, key, None)) for key in ['name','num_id','level','herolist','favor_hero_list','hero_show_id','daily_task','is_get_svr_activity']]))
                print('[LOBBY_UI] ' + repr(moba.g_ui_mgr.cur_ui.__class__) + ' ' + repr(getattr(moba.g_ui_mgr.cur_ui, '__dict__', {}).keys()))
            except Exception:
                import traceback
                print('[LOBBY_STATE_ERROR] ' + traceback.format_exc())
        moba.callback(15, report_state)
        moba.callback(35, report_state)
    except Exception:
        import traceback
        print('[GATE_ERROR] ' + traceback.format_exc())
moba.callback(2, _local_inspect)

