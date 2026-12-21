# coding: utf-8
"""Native settings surrender, shared by public and phone-hosted battles."""


def active():
    import moba
    sync = getattr(moba, '_local_hero_sync', None)
    return sync if sync is not None and sync.bound and sync.running and not sync.outcome and not sync.error else None


def finish(sync, actor):
    if not sync.host or sync.outcome or sync.error:
        return
    if actor not in (sync.me['id'], sync.remote['id']):
        return
    camp = sync.entities[actor].camp
    if camp not in (1, 2):
        raise ValueError('invalid surrender camp')
    # Native score calculation and map finish callbacks; pre_battle_finish is
    # already replicated as an ordered, acknowledged outcome event.
    sync.moba.combatOffline = True
    sync.moba.combatLocal = True
    sync.avatar.local_battle_finish(3 - camp)
    print('[LOCAL_SURRENDER] actor=%s winner=%s' % (actor, 3-camp))


def request(sync):
    if active() is not sync or getattr(sync, '_surrender_requested', False):
        return
    if sync.host:
        finish(sync, sync.me['id'])
    else:
        sync.command('surrender')
    sync._surrender_requested = True


def enable():
    import moba
    from local_world_sync import WorldSync
    from ui.ViewModelImpl.settings.SettingBasicViewModelImpl import SettingBasicViewModelImpl as Settings
    if getattr(WorldSync, '_surrender_enabled', False):
        return
    WorldSync._surrender_enabled = True
    from local_battle_sync import HeroSync
    def label(sync):
        if not sync.outcome:
            return HeroSync.update_network_label(sync)
    def smooth(sync, now):
        if sync.outcome:
            sync.motion.clear()
            return
        return HeroSync.smooth_positions(sync, now)
    # Scene objects disappear before the reliable outcome acknowledgement.
    # Keep transport alive but stop all visual reads during that interval.
    WorldSync.update_network_label = label
    WorldSync.smooth_positions = smooth
    original_apply = WorldSync.apply
    def apply(sync, response):
        selected = None
        if sync.host and not sync.outcome and response.get('status') != 'aborted' and response.get('control_sync_connected'):
            selected = next((c for c in response.get('commands', []) if c['kind'] == 'surrender' and c['seq'] > sync.ack), None)
        if selected is None:
            return original_apply(sync, response)
        filtered = dict(response)
        filtered['commands'] = [c for c in response['commands'] if c['seq'] < selected['seq']]
        original_apply(sync, filtered)
        finish(sync, sync.remote['id'])
        sync.ack = selected['seq']
    WorldSync.apply = apply
    original_check = Settings.check_suspend_and_exit_state
    def interrupted():
        sync = getattr(moba, '_local_hero_sync', None)
        return sync if sync is not None and not sync.outcome and (sync.error or not sync.connected) else None
    def check(view):
        original_check(view)
        if interrupted():
            view.exit_visible = True
            view.exit_enabled = True
            view.exit_is_surrender = False
            view.exit_title = u'退出对局'.encode('utf8')
        elif active():
            view.exit_visible = True
            view.exit_enabled = True
            view.exit_is_surrender = True
            view.exit_title = u'投降'.encode('utf8')
    Settings.check_suspend_and_exit_state = check
    # Original server cooldown is not applicable to cooperative local AI games.
    for name in ('init_surrender_info', 'set_surrender_time', 'set_surrender_init_time', 'set_surrender_enable'):
        def wrap(original):
            def timer(view, *args, **kwargs):
                if interrupted():
                    view.exit_visible = True
                    view.exit_enabled = True
                    view.exit_title = u'退出对局'.encode('utf8')
                    return
                if active():
                    view.exit_enabled = True
                    view.exit_title = u'投降'.encode('utf8')
                    return
                return original(view, *args, **kwargs)
            return timer
        setattr(Settings, name, wrap(getattr(Settings, name)))
    original_exit = Settings._on_touch_exit_btn
    def exit_battle(view):
        broken = interrupted()
        if broken is not None:
            from ui.common_ui import CommonUIMgr
            from client_data import UIData
            def abandon():
                if getattr(moba, '_local_hero_sync', None) is not broken:
                    return
                import local_room_ui
                local_room_ui.mark_abandoned(broken.config['match_id'])
                broken.stop()
                broken.error = 'battle abandoned by player'
                moba.g_ui_mgr.receive_msg(UIData.MSG_CLOSE_NEW_SETTING)
                broken.avatar.back_to_hall()
            broken._recovery_exit_confirm = abandon
            CommonUIMgr.get_ui('common_pop').show_question(
                u'退出并结束旧对局？恢复网络后可重新创建房间。'.encode('utf8'),
                confirm_cb=abandon)
            return
        sync = active()
        if sync is None:
            return original_exit(view)
        from ui.common_ui import CommonUIMgr
        from client_data import UIData
        def confirmed():
            if active() is sync:
                moba.g_ui_mgr.receive_msg(UIData.MSG_CLOSE_NEW_SETTING)
                request(sync)
        # Keep callback alive for the native C++ binding.
        sync._surrender_confirm = confirmed
        CommonUIMgr.get_ui('common_pop').show_question(
            u'确定投降吗？将结束双方的本局战斗，并按失败结算。'.encode('utf8'), confirm_cb=confirmed)
    Settings._on_touch_exit_btn = exit_battle
