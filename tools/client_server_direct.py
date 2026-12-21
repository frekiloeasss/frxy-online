# coding: utf-8
"""Native server rooms: one authenticated server path for all battle traffic."""
import json
import os
import local_battle_sync as battle

PlainConnection = next(cls for cls in battle.BattleConnection.__mro__
                       if cls.__name__ == 'BattleConnection')


class ServerConnection(PlainConnection):
    # Deliberately inherits the HTTP exchange itself: no peer factory, ICE
    # process, state stripping, peer socket, or phone listener is constructed.
    pass


def enable(env, standalone=False):
    import moba
    import local_room_ui as w
    import local_native_rooms as native
    import local_virtual_network as network
    import local_player_profile as profile
    import local_peer_transport as peers
    import local_rtc_transport as rtc

    for registry in (peers.ACTIVE, rtc.ACTIVE):
        for peer in list(registry.values()):
            peer.close()
        registry.clear()
    battle.BattleConnection = ServerConnection

    def settings_open(settings):
        settings.close()
        box = w.panel(settings.canvas, 300, 240, 1320, 600, (22, 31, 47))
        settings.dialog = box
        box.setLocalZOrder(30)
        w.label(box, u'联机设置 · 服务器连接', 660, 525, 42)
        ui = native.ACTIVE
        url = ui.auth['url'] if ui else 'http://127.0.0.1:18765'
        w.label(box, u'当前服务器：' + url, 660, 435, 28)
        w.label(box, u'对战 → 创建房间；朋友输入四位房间码加入', 660, 350, 30)
        w.label(box, u'第二人加入后选英雄，30 秒倒计时结束开局', 660, 285, 28)
        w.label(box, u'两人登录不同账号，使用同一服务器地址', 660, 220, 26)
        w.label(box, u'账号、房间和对局数据均连接当前服务器', 660, 155, 25)
        w.button(box, u'关闭', 490, 45, 340, settings.close)
    network.SettingsUI.open = settings_open
    network.enable()
    profile.enable()

    original_request = native.NativeRooms.request
    def request(ui, path, body=None, action='state'):
        if action == 'create':
            body = dict(body or {}, native=True, teams='together', transport='server')
        if action == 'select':
            body = dict(body or {})
            hero = body.get('hero_id', 0)
            body['fashion_id'] = moba.avatar.hero_dress_map.get(hero, {}).get('dress_fashion', 0)
            ui.server_last_skin = (hero, body['fashion_id'])
        return original_request(ui, path, body, action)
    native.NativeRooms.request = request

    original_tick = native.NativeRooms.tick
    def tick(ui):
        if ui.picking and not ui.busy:
            vm = getattr(moba.g_ui_mgr.cur_ui, 'viewModel', None)
            hero = int(getattr(vm, 'hero_id', 0) or 0)
            fashion = moba.avatar.hero_dress_map.get(hero, {}).get('dress_fashion', 0)
            if hero and getattr(ui, 'server_last_skin', None) != (hero, fashion):
                ui.action('select', dict(hero_id=hero))
        return original_tick(ui)
    native.NativeRooms.tick = tick

    original_prepare = battle.HeroSync.prepare
    def prepare(sync, avatar):
        original_prepare(sync, avatar)
        for aid, entry_id in sync.avatar_ids.items():
            entry = next(p for p in sync.config['lineup'] if p['id'] == entry_id)
            moba.battle_infos['playerinfos'][aid]['fashion_id'] = entry.get('fashion_id', 0)
        cls = type(avatar)
        original_ai = cls.get_left_ai_hero_info
        def ai_info(owner):
            result = original_ai(owner)
            for entry in sync.config['lineup']:
                info = result[2].get(entry['camp'], {}).get(entry['hero_id'])
                if info is not None:
                    info[3] = entry.get('fashion_id', 0)
            return result
        sync.restore.append((cls, 'get_left_ai_hero_info', original_ai))
        cls.get_left_ai_hero_info = ai_info
    battle.HeroSync.prepare = prepare

    original_launch = battle.launch
    def launch(config):
        room = native.ACTIVE.room
        if room.get('transport') != 'server':
            moba.show_tip(w.text(u'请两人使用服务器连接版重新创建房间'), 4)
            native.ACTIVE.in_match = False
            native.ACTIVE.action('leave')
            return
        config.update(transport='server', seed=room['match']['seed'])
        return original_launch(config)
    battle.launch = launch

    original_label = battle.HeroSync.update_network_label
    def label(sync):
        sync.network['route'] = 'server-direct'
        original_label(sync)
        node = getattr(sync, 'network_label', None)
        if node:
            caption = (u'服务器连接 | %.0fms' % sync.network.get('rtt_ms', 0)
                       if sync.connected else u'正在连接对局服务器')
            node.setString(w.text(caption))
    battle.HeroSync.update_network_label = label

    import local_world_sync as world
    original_status = world.WorldSync.write_status
    def status(sync):
        sync.network['route'] = 'server-direct'
        original_status(sync)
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
                         server=sync.config['url'], connected=sync.connected, error=sync.error,
                         humans=humans, tick=sync.tick, applied_tick=sync.last_tick,
                         peer_instances=len(peers.ACTIVE)+len(rtc.ACTIVE), network=sync.network)
            path = battle.DOCS+'/local_server_direct_status.json'
            with open(path+'.tmp', 'wb') as stream:
                stream.write(json.dumps(value).encode('utf8'))
            os.rename(path+'.tmp', path)
        except (IOError, OSError, AttributeError, ReferenceError, TypeError, ValueError):
            pass
    world.WorldSync.write_status = status

    # Keep the authenticated login/resource gate from the frozen R13 runtime.
    # Starting the game no longer displays a phone/Pgy transport chooser.
    public_login = env['_open_local_login']
    def servers(manager):
        manager.pulling_server_list = False
        moba.callback(.1, public_login)
    env['ServerManager'].pull_server_list = servers
    env['LOCAL_CLIENT_REVISION'] = '20260908-server-direct-r16'
    print('[SERVER_DIRECT_ENABLED]')
