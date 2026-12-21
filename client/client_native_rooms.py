# coding: utf-8
"""Native TeamRoom view adapter for the authenticated cooperative room service."""
import time
import traceback
import local_room_ui

ACTIVE = None


class NativeRooms(local_room_ui.RoomsUI):
    def __init__(self, auth):
        self.native_vm = None
        self.entering = False
        self.hero_chosen = False
        self.returning_from_pick = False
        self.selection_deadline = 0
        self.selection_pending = None
        self.last_submitted_selection = None
        self.selection_vm = None
        self._pick_enter_token = None
        self._pick_exit = None
        super(NativeRooms, self).__init__(auth)

    def _begin_pick_exit(self, next_room=None):
        """Keep the native exit pending until its actual state change occurs."""
        import moba
        import local_lane_selection
        current_room = self.room or {}
        match = (next_room or {}).get('match') or {}
        key = (current_room.get('code'), self.auth.get('user_id'), match.get('id'))
        pending = getattr(self, '_pick_exit', None)
        if pending is None or pending['key'] != key or pending['avatar'] is not moba.avatar:
            if pending is not None:
                self._cancel_pick_launch(pending)
            self._pick_exit = dict(key=key, avatar=moba.avatar,
                avatar_id=getattr(moba.avatar, 'id', None), requested=False,
                next_attempt=0., attempts=0, requested_at=0., home_seen=False,
                launch_token=None)
            print('[NATIVE_PICKER_EXIT_BEGIN] room=%s match=%s' % (key[0], key[2]))
        # A queued init_local_battle(6) belongs to the obsolete selecting phase.
        self._pick_enter_token = None
        self.selection_pending = None
        self.picking = False
        self.returning_from_pick = True
        local_lane_selection.clear(self)

    def _cancel_pick_launch(self, pending):
        import moba
        token = pending.get('launch_token')
        match_id = pending['key'][2]
        sync = getattr(moba, '_local_hero_sync', None)
        running = (match_id and sync and getattr(sync, 'running', False)
            and sync.config.get('match_id') == match_id)
        state = getattr(moba.g_game_ctrl, 'current_state', None).__class__.__name__
        if (token is not None and getattr(moba, '_local_sync_launch_token', None) is token
                and not running and state not in ('LoadingState', 'BattleState')):
            moba._local_sync_launch_token = None
            self.in_match = False

    def _advance_pick_exit(self):
        import moba
        pending = getattr(self, '_pick_exit', None)
        if pending is None:
            return
        room = self.room or {}
        key = pending['key']
        current_match = (room.get('match') or {}).get('id')
        if (not self.alive or ACTIVE is not self
                or self.auth.get('user_id') != key[1]
                or moba.avatar is not pending['avatar']
                or getattr(moba.avatar, 'id', None) != pending['avatar_id']
                or (room and room.get('code') != key[0])
                or (key[2] and (not room
                    or room.get('phase') not in ('loading', 'awaiting_adapter')
                    or current_match != key[2]))):
            self._cancel_pick_launch(pending)
            self._pick_exit = None
            return
        sync = getattr(moba, '_local_hero_sync', None)
        if (key[2] and sync and getattr(sync, 'running', False)
                and getattr(sync, 'avatar', None) is moba.avatar
                and sync.config.get('match_id') == key[2]):
            self._pick_exit = None
            self.selection_vm = None
            return
        state = getattr(moba.g_game_ctrl, 'current_state', None).__class__.__name__
        if state == 'HomeBaseState':
            if not pending['home_seen']:
                print('[NATIVE_PICKER_EXIT_HOME] match=%s' % key[2])
            pending['home_seen'] = True
            pending['requested'] = False
            self.picking = False
            if not key[2]:
                self._pick_exit = None
                self.selection_vm = None
            # For an upcoming match, retain this context until its sync starts:
            # a delayed native picker UI may still arrive after this home frame.
            return
        if state != 'HeroSelectState':
            return
        pending['home_seen'] = False
        now = time.time()
        if now < pending['next_attempt']:
            return
        vm = getattr(moba.g_ui_mgr.cur_ui, 'viewModel', None)
        if not (vm and hasattr(vm, 'heroMgr') and hasattr(vm, '_back_select_ui')):
            from client_data import UIData
            picker = moba.g_ui_mgr.get_ui(UIData.CONST_UI_V2_SELECT)
            vm = getattr(picker, 'viewModel', None) or getattr(self, 'selection_vm', None)
        if not (vm and hasattr(vm, 'heroMgr') and hasattr(vm, '_back_select_ui')):
            return
        self.selection_vm = vm
        try:
            if pending['requested'] or pending['attempts'] >= 3:
                # The normal callback should enter home after 0.1 seconds. If
                # it failed after returning, use its existing native final step.
                from common_script import const
                moba.avatar.back_to_hall_in_select(const.HSM_STATE_ID_HOME_BASE)
                print('[NATIVE_PICKER_EXIT_FALLBACK] match=%s' % key[2])
            else:
                vm._back_select_ui()
                print('[NATIVE_PICKER_EXIT_REQUEST] match=%s' % key[2])
            pending['requested'] = True
            pending['requested_at'] = now
            pending['next_attempt'] = now + 5.
        except Exception:
            pending['attempts'] += 1
            pending['next_attempt'] = now + (5. if pending['attempts'] > 3 else .5)
            print('[NATIVE_PICKER_EXIT_ERROR] ' + traceback.format_exc())

    def request(self, path, body=None, action='state'):
        if action in ('create', 'join'):
            body = dict(body or {})
            body['loadout_sync'] = True
        return super(NativeRooms, self).request(path, body, action)

    def queue_selection(self, body):
        import moba
        import local_selection_loadout
        if not self.room:
            return
        if self.room.get('phase') == 'loading':
            sync = getattr(moba, '_local_hero_sync', None)
            if (not local_selection_loadout.can_change_loading(self, sync)
                    or set(body) != set(('player_skill', 'confirm'))
                    or body.get('confirm') is not False
                    or body.get('player_skill') not in local_selection_loadout.SKILL_IDS):
                return
        elif self.room.get('phase') != 'selecting':
            return
        # Keep only the latest intent while a poll or earlier click is pending.
        self.selection_pending = dict(body)

    def flush_selection(self):
        body = self.selection_pending
        if not body or self.busy:
            return
        self.selection_pending = None
        # A native popup or HTTP poll may outlive the loading screen. Recheck
        # before sending a queued intent, including after waiting for busy.
        if not self.room:
            return
        if self.room.get('phase') == 'loading':
            import moba
            import local_selection_loadout
            if (not local_selection_loadout.can_change_loading(
                    self, getattr(moba, '_local_hero_sync', None))
                    or set(body) != set(('player_skill', 'confirm'))
                    or body.get('confirm') is not False
                    or body.get('player_skill') not in local_selection_loadout.SKILL_IDS):
                return
        elif self.room.get('phase') != 'selecting':
            return
        self.action('select', body)

    def capture_selection(self, vm):
        import moba
        import local_selection_loadout
        if not self.picking or not self.picker_initialized:
            return
        body = local_selection_loadout.selected(vm, moba.avatar)
        if not body['hero_id']:
            return
        self.last_submitted_selection = local_selection_loadout.selection_key(body)
        self.hero_chosen = False
        body['confirm'] = False
        self.queue_selection(body)

    def enter_room(self):
        import moba
        from common_script.consts.const_combat import BattleMode
        if self.entering or self.in_match:
            return
        self.entering = True
        if len(moba.avatar.rec_today_rec_times) < 4:
            moba.avatar.rec_today_rec_times = [0, 0, 0, 0]
        if not moba.avatar.qualify_level.no:
            moba.avatar.qualify_level.no = 1
        try:
            moba.avatar.on_create_custom_room(BattleMode.BATTLEMODE_CUSTOMIZE,
                                             {'id': self.room['code']}, True)
            self.native_vm = moba.g_ui_mgr.cur_ui.viewModel
        finally:
            self.entering = False

    def draw(self):
        import moba
        if self.picking or self.returning_from_pick:
            return
        if not self.room:
            self.hero_chosen = False
            if self.native_vm:
                self.native_vm = None
                moba.avatar.leave_room_success()
            return
        if self.room.get('phase') == 'selecting':
            self.pick_hero()
            return
        if self.in_match:
            if self.native_vm:
                self.native_vm = None
                moba.avatar.back_to_main_ui()
            return
        if not self.native_vm and not self.entering:
            self.enter_room()
        vm = self.native_vm
        if vm is None:
            return
        room = self.room
        players = sorted(room['players'].values(), key=lambda p: p['user_id'] != room['host'])
        rv = vm.room_view_model
        for camp, models in ((1, rv.blue_camp_model_list), (2, rv.red_camp_model_list)):
            for i, model in enumerate(models):
                if camp == 1 and i < len(players):
                    p = players[i]
                    own = p['user_id'] == self.auth['user_id']
                    ident = moba.avatar.id if own else 'local-room-%s' % p['user_id']
                    name = p['nickname']
                    model.fill_player(dict(id=ident, name=local_room_ui.text(name),
                        icon_id=232901, qualify_level=1, team_index=camp,
                        team_position=i+1, is_ai=False, is_friend=True))
                    model.set_captain(p['user_id'] == room['host'])
                    model.qualify_text = local_room_ui.text(self.hero_name(p['hero_id']))
                elif camp == 1 and i == 1:
                    model.set_empty()
                    model.player_name = local_room_ui.text(u'等待朋友加入')
                else:
                    model.fill_player(dict(id='local-ai-%s-%s' % (camp, i),
                        name=local_room_ui.text(u'人机'), is_ai=True, team_index=camp,
                        team_position=i+1, qualify_level=1))
                model.can_change_pos = False
                model.show_kick_btn = False
        me = next(p for p in players if p['user_id'] == self.auth['user_id'])
        # Both peers use the native action button; server enforces host ownership.
        vm.is_captain = True
        vm.show_ai_btn = False
        vm.match_btn_enabled = not self.busy and room['phase'] == 'waiting' and len(players) == 2 and room['host'] == me['user_id']
        vm.match_btn_model.local_btn_enabled = vm.match_btn_enabled
        vm.match_btn_text = local_room_ui.text((u'开始选人' if len(players) == 2 else u'等待队友加入') if room['host'] == me['user_id'] else u'等待房主开始')
        vm.battle_name = local_room_ui.text(u'组队打人机')
        if vm.room_code_mgr:
            vm.room_code_mgr.receive_code(int(room['code']))

    def primary(self):
        print('[NATIVE_ROOM_PRIMARY] busy=%s' % self.busy)
        if self.busy or not self.room:
            return
        room = self.room
        me = next(p for p in room['players'].values() if p['user_id'] == self.auth['user_id'])
        if room['host'] == me['user_id']:
            self.action('start', {'revision': room['revision']})
        else:
            import moba
            moba.show_tip(local_room_ui.text(u'等待房主开始选人'), 2)

    def consume(self):
        import moba
        before_launch_token = getattr(moba, '_local_sync_launch_token', None)
        for action, ok, value in self.results:
            if action in ('lane', 'lane_swap') and not ok:
                moba.show_tip(local_room_ui.text(value), 3)
            if action == 'profile' and ok:
                role = value.get('role', {})
                self.profile_player_skill = role.get('player_skill', 901)
            if action == 'select' and not ok:
                self.hero_chosen = False
                vm = getattr(moba.g_ui_mgr.cur_ui, 'viewModel', None)
                if self.picking and vm and hasattr(vm, 'heroMgr') and self.room:
                    me = next(p for p in self.room['players'].values() if p['user_id'] == self.auth['user_id'])
                    moba.avatar.local_select_hero(moba.avatar.id, me['hero_id'])
                    vm.on_change_hero_dress(me['hero_id'], me.get('fashion_id', 0), 0, me.get('fashion_id', 0))
                    moba.avatar.local_change_player_skill(moba.avatar.id, me.get('player_skill', 901))
                    self.last_submitted_hero = me['hero_id']
                    self.last_submitted_selection = None
            if ok and isinstance(value, dict) and value.get('phase') == 'selecting':
                self.selection_deadline = time.time() + value.get('selection_remaining_ms', 0) / 1000.0
            ending = (ok and isinstance(value, dict) and value.get('phase') in ('loading', 'waiting'))
            closed = action == 'state' and not ok and (u'尚未加入' in value or u'不存在' in value)
            if (ending or closed) and (self.picking or self.returning_from_pick
                    or getattr(self, '_pick_exit', None) is not None):
                self._begin_pick_exit(value if ending else None)
        super(NativeRooms, self).consume()
        # The HTTP worker can append a result after the prepass above. The base
        # consumer may have drained it and launched before we saw its phase.
        room = self.room or {}
        if (room.get('phase') in ('loading', 'awaiting_adapter') and room.get('match')
                and (self.picking or getattr(self, '_pick_enter_token', None) is not None)):
            self._begin_pick_exit(room)
        pending = getattr(self, '_pick_exit', None)
        launch_token = getattr(moba, '_local_sync_launch_token', None)
        if (pending is not None and pending['key'][2]
                and ((self.room or {}).get('match') or {}).get('id') == pending['key'][2]
                and launch_token is not None and launch_token is not before_launch_token):
            pending['launch_token'] = launch_token
        self._advance_pick_exit()
        sync = getattr(moba, '_local_hero_sync', None)
        if self.in_match and sync and sync.running and self.room and self.room.get('match'):
            import local_selection_loadout
            local_selection_loadout.refresh_room(sync, self.room)

    def pick_hero(self):
        import moba
        self.picking = True
        self.hero_chosen = False
        self.picker_initialized = False
        self.last_submitted_hero = None
        self.last_submitted_selection = None
        self.selection_vm = None
        self.native_vm = None
        self._pick_exit = None
        token = object()
        self._pick_enter_token = token
        avatar = moba.avatar
        room_code = self.room.get('code')
        uid = self.auth.get('user_id')
        moba.avatar.back_to_main_ui()
        deadline = time.time() + 20
        def enter():
            if (not self.alive or ACTIVE is not self or not self.picking
                    or getattr(self, '_pick_enter_token', None) is not token
                    or moba.avatar is not avatar or self.auth.get('user_id') != uid):
                return
            if (not self.room or self.room.get('code') != room_code
                    or self.room.get('phase') != 'selecting'):
                return
            if moba.g_game_ctrl.current_state.__class__.__name__ != 'HomeBaseState':
                if time.time() < deadline:
                    moba.callback(.5, enter)
                else:
                    self.picking = False
                    moba.show_tip(local_room_ui.text(u'选人界面打开失败，请重试'), 3)
                return
            moba.from_home_match_or_training = 1
            moba.avatar.init_local_battle(6)
        moba.callback(.5, enter)

    def finish_pick(self, vm, cancel=False):
        import moba
        if not cancel:
            hero = int(vm.hero_id or 0)
            if hero not in [r['id'] for r in self.catalog]:
                moba.show_tip(local_room_ui.text(u'请选择已拥有的英雄'), 3)
                return
            import local_selection_loadout
            body = local_selection_loadout.selected(vm, moba.avatar)
            self.last_submitted_selection = local_selection_loadout.selection_key(body)
            body['confirm'] = True
            self.queue_selection(body)
            self.hero_chosen = True
            return
        # Leaving selection leaves the room, so the other peer cannot start a
        # match with a participant who has returned to the lobby.
        if self.busy:
            moba.callback(.3, lambda: self.finish_pick(vm, cancel))
            return
        self.action('leave')
        self.selection_vm = vm
        self._begin_pick_exit()

    def tick(self):
        import moba
        if not self.alive:
            return
        try:
            self.consume()
            self._advance_pick_exit()
            import local_lane_selection
            self.flush_selection()
            local_lane_selection.flush(self)
            state = getattr(moba.g_game_ctrl, 'current_state', None).__class__.__name__
            if self.returning_from_pick and state == 'HomeBaseState':
                self.returning_from_pick = False
                self.draw()
            if self.picking:
                vm = getattr(moba.g_ui_mgr.cur_ui, 'viewModel', None)
                if vm and hasattr(vm, 'heroMgr'):
                    self.selection_vm = vm
                    import math
                    vm.t_side = 0
                    if not self.picker_initialized:
                        me = next(p for p in self.room['players'].values() if p['user_id'] == self.auth['user_id'])
                        moba.avatar.local_select_hero(moba.avatar.id, me['hero_id'])
                        self.last_submitted_hero = me['hero_id']
                        moba.avatar.local_change_player_skill(moba.avatar.id, me.get('player_skill', getattr(self, 'profile_player_skill', 901)))
                        self.picker_initialized = True
                    # Confirmation does not prevent a later correction before
                    # the shared timer ends; a change clears confirmation.
                    vm.can_select_hero = True
                    vm.update_ok_btn_state(True)
                    import local_selection_loadout
                    body = local_selection_loadout.selected(vm, moba.avatar)
                    fingerprint = local_selection_loadout.selection_key(body)
                    if body['hero_id'] and fingerprint != self.last_submitted_selection:
                        self.last_submitted_selection = fingerprint
                        self.last_submitted_hero = body['hero_id']
                        body['confirm'] = False
                        self.hero_chosen = False
                        self.queue_selection(body)
                    vm.show_player_list = False
                    seconds = max(0, int(math.ceil(self.selection_deadline - time.time())))
                    vm.select_time = seconds
                    vm.stop_time_count = True
                    vm.btn_ok_title = local_room_ui.text((u'已确定，可重选 · %d秒' if self.hero_chosen else u'确定英雄 · %d秒') % seconds)
                    import local_lane_selection
                    local_lane_selection.draw(self, moba.g_ui_mgr.cur_ui.widget)
            sync = getattr(moba, '_local_hero_sync', None)
            import local_selection_loadout
            if self.in_match:
                local_selection_loadout.draw_loading(self, sync)
            else:
                local_selection_loadout.clear_loading(self)
            if self.in_match and sync and (getattr(sync, 'completed', False) or sync.error) and state == 'HomeBaseState':
                sync.stop()
                moba._local_hero_sync = None
                self.in_match = False
                self.action('leave')
            loading = local_selection_loadout.can_change_loading(self, sync)
            if (not self.in_match or loading) and not self.busy and self.catalog and time.time() >= self.next_poll:
                self.next_poll = time.time() + 1
                if self.room:
                    self.request('/api/rooms/state', None, 'state')
        except Exception:
            print('[NATIVE_ROOM_ERROR] ' + traceback.format_exc())
        moba.callback(.25, self.tick)


def install(auth):
    global ACTIVE
    import moba
    import local_selection_loadout
    local_selection_loadout.enable()
    from ui.ViewModelImpl.team_room.TeamRoomViewModelImp import TeamRoomViewModelImp
    from ui.v2.team_room.TeamRoomController import RoomMainController
    from client_data.ui_templates.ViewModels.battle.BattleModeListViewModel import BattleModeListViewModel
    from ui.ViewModelImpl.hero_select_ui.HeroSelectUIViewModelImpl import HeroSelectUIViewModelImpl
    if ACTIVE:
        pending = getattr(ACTIVE, '_pick_exit', None)
        if pending is not None:
            ACTIVE._cancel_pick_launch(pending)
            ACTIVE._pick_exit = None
        ACTIVE._pick_enter_token = None
        local_selection_loadout.clear_loading(ACTIVE)
        ACTIVE.alive = False
    if not getattr(TeamRoomViewModelImp, '_local_native_patched', False):
        original_recommend = TeamRoomViewModelImp.init_recommend_tip
        def recommend(vm):
            if 'team_with_recommend' not in moba.avatar.friend_tasks_finish_status:
                vm.recommend_tip_vis = False
                vm.recommend_coin_vis = False
                return
            return original_recommend(vm)
        TeamRoomViewModelImp.init_recommend_tip = recommend
        original_start = TeamRoomViewModelImp.require_start_match
        def primary(vm):
            if ACTIVE and ACTIVE.room:
                return ACTIVE.primary()
            return original_start(vm)
        TeamRoomViewModelImp.require_start_match = primary
        original_require_leave = TeamRoomViewModelImp.require_leave
        def require_leave(vm):
            if ACTIVE and ACTIVE.room:
                return ACTIVE.action('leave')
            return original_require_leave(vm)
        TeamRoomViewModelImp.require_leave = require_leave
        original_click = RoomMainController.on_btn_start_match_clicked
        def click(controller, *args):
            if ACTIVE and ACTIVE.room:
                return ACTIVE.primary()
            return original_click(controller, *args)
        RoomMainController.on_btn_start_match_clicked = click
        original_battle_click = BattleModeListViewModel.click_battle
        def battle_click(vm, model):
            from common_script.consts.const_combat import BattleMode
            if ACTIVE and model.battle_mode == BattleMode.BATTLEMODE_CUSTOMIZE:
                return moba.avatar.create_custom_room(model.battle_mode)
            return original_battle_click(vm, model)
        BattleModeListViewModel.click_battle = battle_click
        original_ok = HeroSelectUIViewModelImpl._on_touch_ok
        original_leave_picker = HeroSelectUIViewModelImpl._on_touch_leave
        def pick_ok(vm):
            if ACTIVE and ACTIVE.picking:
                return ACTIVE.finish_pick(vm)
            return original_ok(vm)
        def pick_cancel(vm):
            if ACTIVE and ACTIVE.picking:
                return ACTIVE.finish_pick(vm, True)
            return original_leave_picker(vm)
        HeroSelectUIViewModelImpl._on_touch_ok = pick_ok
        HeroSelectUIViewModelImpl._on_touch_leave = pick_cancel
        original_select = HeroSelectUIViewModelImpl._on_select_hero
        def select_hero(vm, model):
            result = original_select(vm, model)
            if ACTIVE and ACTIVE.picking:
                ACTIVE.capture_selection(vm)
            return result
        HeroSelectUIViewModelImpl._on_select_hero = select_hero
        original_dress = HeroSelectUIViewModelImpl.on_change_hero_dress
        def dress(vm, *args):
            result = original_dress(vm, *args)
            if ACTIVE and ACTIVE.picking:
                ACTIVE.capture_selection(vm)
            return result
        HeroSelectUIViewModelImpl.on_change_hero_dress = dress
        TeamRoomViewModelImp._local_native_patched = True
    cls = type(moba.avatar)
    if not getattr(cls, '_local_native_patched', False):
        original_create = cls.create_custom_room
        original_leave = cls.leave_room
        original_join = cls.check_can_use_team_room_code
        def create(avatar, mode):
            from common_script.consts.const_combat import BattleMode
            if ACTIVE and mode == BattleMode.BATTLEMODE_CUSTOMIZE:
                return ACTIVE.action('create', {'teams': 'together', 'native': True})
            return original_create(avatar, mode)
        def join(avatar, code):
            if ACTIVE:
                return ACTIVE.action('join', {'code': str(code).zfill(4)})
            return original_join(avatar, code)
        def leave(avatar):
            if ACTIVE and ACTIVE.room:
                return ACTIVE.action('leave')
            return original_leave(avatar)
        original_skill = cls.set_player_skill
        def skill(avatar, skill_id):
            if ACTIVE and (ACTIVE.picking or ACTIVE.in_match):
                if (avatar is not moba.avatar or not ACTIVE.alive
                        or skill_id not in local_selection_loadout.SKILL_IDS):
                    return
                if ACTIVE.picking:
                    result = original_skill(avatar, skill_id)
                    vm = getattr(ACTIVE, 'selection_vm', None)
                    if vm is not None:
                        ACTIVE.capture_selection(vm)
                    return result
                sync = getattr(moba, '_local_hero_sync', None)
                if local_selection_loadout.can_change_loading(ACTIVE, sync):
                    ACTIVE.queue_selection(dict(player_skill=skill_id, confirm=False))
                return
            return original_skill(avatar, skill_id)
        cls.set_player_skill = skill
        cls.create_custom_room = create
        cls.check_can_use_team_room_code = join
        cls.leave_room = leave
        cls._local_native_patched = True
    if local_room_ui.ACTIVE:
        local_room_ui.ACTIVE.alive = False
        canvas = local_room_ui.ACTIVE.canvas
        if canvas is not None:
            canvas.removeFromParent()
    ACTIVE = NativeRooms(auth)


def enable():
    local_room_ui.install = install
