# coding: utf-8
"""Selection loadouts cross the room, native bootstrap and loading boundary."""
import json

SKILLS = [(901, u'加速器'), (906, u'驯兽锤'), (908, u'小火箭'),
          (915, u'天雷'), (904, u'瞬身玉'), (914, u'净化剂'), (36001, u'缩小灯')]
SKILL_IDS = frozenset(key for key, name in SKILLS)


def selected(vm, avatar):
    import local_loadout
    hero = int(getattr(vm, 'hero_id', 0) or 0)
    fashion = int(getattr(vm, 'fashion_id', 0) or 0)
    skill = int(getattr(vm, 'skill', 0) or getattr(avatar, 'player_skill_id', 901) or 901)
    return dict(hero_id=hero, fashion_id=fashion, player_skill=skill,
                rune_info=local_loadout.selection_runes(hero))


def selection_key(body):
    return (body['hero_id'], body['fashion_id'], body['player_skill'],
            tuple(sorted((int(k), v) for k, v in body.get('rune_info', {}).items())))


def replace_entity_skill(entity, skill):
    """Use the native replacement and button tag, including on remote AIHero."""
    from common_script.consts import const_sk_mgr
    old = getattr(entity, 'player_skill_id', 901)
    if old == skill:
        return
    entity.player_skill_id = skill
    # PlayerHero's offline setter also does this. Native replace_skill only
    # replaces occurrences of old, so repeating it is safe. AIHero and guest
    # online setters do not execute PlayerHero's local notification callback.
    entity.sk_mgr.replace_skill(old, skill)
    entity.sk_mgr.change_tag(const_sk_mgr.INPUT_KEY_PSKILL, skill)


def apply_lineup(sync, lineup, revision=None, locked=None):
    if revision is not None and revision < sync.config.get('loadout_revision', 1):
        return
    if not isinstance(lineup, list) or len(lineup) != len(sync.config['lineup']):
        raise ValueError('invalid loadout lineup')
    incoming = dict((p['id'], p) for p in lineup)
    if len(incoming) != len(lineup):
        raise ValueError('duplicate loadout player')
    for entry in sync.config['lineup']:
        new = incoming.get(entry['id'])
        if new is None or any(new.get(k) != entry.get(k)
                              for k in ('user_id', 'hero_id', 'camp', 'fashion_id')):
            raise ValueError('loadout changed locked hero or skin')
        if new.get('player_skill', 901) not in SKILL_IDS:
            raise ValueError('invalid loadout skill')
    for entry in sync.config['lineup']:
        new = incoming[entry['id']]
        entry['player_skill'] = new.get('player_skill', 901)
        entity = getattr(sync, 'entities', {}).get(entry['id'])
        if entity is not None:
            replace_entity_skill(entity, entry['player_skill'])
    avatar = sync.avatar
    avatar.player_skill_id = sync.me.get('player_skill', 901)
    infos = getattr(sync.moba, 'battle_infos', {}).get('playerinfos', {})
    for aid, eid in getattr(sync, 'avatar_ids', {}).items():
        entry = incoming[eid]
        if aid in infos:
            infos[aid]['player_skill'] = entry.get('player_skill', 901)
    if revision is not None:
        sync.config['loadout_revision'] = revision
    if locked is not None:
        # Read-only room polls and battle replies can cross in flight. The
        # server freezes a loadout permanently without increasing its revision;
        # a same-revision older room copy must not reopen the loading controls.
        sync.config['loadout_locked'] = bool(sync.config.get('loadout_locked') or locked)


def refresh_room(sync, room):
    match = room.get('match') or {}
    if match.get('id') != sync.config['match_id']:
        return
    apply_lineup(sync, match['lineup'], match.get('loadout_revision', 1),
                 match.get('loadout_locked', False))


def prepare_loadout(sync, avatar):
    """Run after native avatar placeholders exist and before hero construction."""
    from common_script.consts import const_hero_dress
    entries = dict((p['id'], p) for p in sync.config['lineup'])
    dress_key = const_hero_dress.HERO_DRESS_TYPE_FASHION
    avatar.player_skill_id = sync.me.get('player_skill', 901)
    for aid, eid in sync.avatar_ids.items():
        entry = entries[eid]
        info = sync.moba.battle_infos['playerinfos'][aid]
        fashion = entry.get('fashion_id', 0)
        info.update(fashion_id=fashion, player_skill=entry.get('player_skill', 901))
        dress = dict(info.get('player_dress', {}))
        dress[dress_key] = fashion
        info['player_dress'] = dress
        av = avatar.all_avatars.get(aid)
        if av is not None:
            av.player_skill_id = entry.get('player_skill', 901)
            av.player_skill = entry.get('player_skill', 901)
        if aid == avatar.id:
            avatar.player_dress_map = dress
    # Native non-training AI bootstrap otherwise inserts default skin 0.
    cls = type(avatar)
    original = cls.get_left_ai_hero_info
    def ai_info(owner):
        result = original(owner)
        for entry in sync.config['lineup']:
            info = result[2].get(entry['camp'], {}).get(entry['hero_id'])
            if info is not None:
                info[1] = entry.get('player_skill', 901)
                info[3] = entry.get('fashion_id', 0)
        return result
    sync.restore.append((cls, 'get_left_ai_hero_info', original))
    cls.get_left_ai_hero_info = ai_info
    import local_loadout
    local_loadout.prepare_lineup(sync)


def _clear_old_canvas(active):
    canvas = getattr(active, 'loadout_canvas', None)
    # A scene transition may already have destroyed the native C++ node. Drop
    # Python references before removal so the next scene can draw its controls.
    active.loadout_canvas = None
    active.loadout_root = None
    active.loadout_fingerprint = None
    active.loadout_controls = []
    if canvas is not None:
        try:
            canvas.removeFromParent()
        except RuntimeError as error:
            if 'already released' not in str(error):
                raise


def _loading_ui():
    import moba
    from client_data import UIData
    return moba.g_ui_mgr.get_ui(UIData.CONST_UI_V2_LOADING)


def _current_loading_session(active, sync):
    """Only the current authenticated loading scene may receive model updates."""
    import moba
    import local_native_rooms
    if not active or not sync or not getattr(active, 'in_match', False):
        return False
    if not getattr(active, 'alive', False) or local_native_rooms.ACTIVE is not active:
        return False
    if getattr(moba, '_local_hero_sync', None) is not sync:
        return False
    if not getattr(sync, 'running', False):
        return False
    if getattr(sync, 'completed', False) or getattr(sync, 'error', None):
        return False
    room = getattr(active, 'room', None) or {}
    match = room.get('match') or {}
    config = getattr(sync, 'config', {})
    if room.get('phase') != 'loading' or not match.get('loadout_sync'):
        return False
    if not match.get('id') or match.get('id') != config.get('match_id'):
        return False
    avatar = getattr(moba, 'avatar', None)
    if not avatar or getattr(sync, 'avatar', None) is not avatar:
        return False
    uid = (getattr(active, 'auth', None) or {}).get('user_id')
    me = getattr(sync, 'me', {})
    if uid is None or me.get('user_id') != uid:
        return False
    players = room.get('players') or {}
    if not any(p.get('user_id') == uid for p in players.values()):
        return False
    if getattr(sync, 'avatar_ids', {}).get(avatar.id) != me.get('id'):
        return False
    state = getattr(moba.g_game_ctrl, 'current_state', None)
    if state.__class__.__name__ != 'LoadingState':
        return False
    return _loading_ui() is not None


def can_change_loading(active, sync):
    """A current, live loading session may change its own unlocked loadout."""
    if not _current_loading_session(active, sync):
        return False
    match = active.room['match']
    return not (getattr(sync, 'connected', False)
                or sync.config.get('loadout_locked') or match.get('loadout_locked'))


def _ignore_touch(*args):
    return


def _detach_loading_item(item):
    binding = getattr(item, '_local_summoner_binding', None)
    item._local_summoner_binding = None
    if not binding:
        return
    active = binding['active']
    bindings = getattr(active, 'native_loadout_bindings', [])
    if binding in bindings:
        bindings.remove(binding)
    node = binding['node']
    try:
        # CCTouchDelegate.destroy does not unregister its native listener. First
        # replace that listener so a recycled, touchable image cannot call it.
        node.addTouchEventListener(_ignore_touch)
        node.setTouchEnabled(binding['touch_enabled'])
    except RuntimeError as error:
        if 'already released' not in str(error):
            raise
    finally:
        binding['delegate'].destroy()


def _close_loading_popup(active):
    token = getattr(active, 'native_loadout_popup_token', None)
    active.native_loadout_popup_token = None
    if token is None:
        return
    import moba
    from client_data import UIData
    popup = moba.g_ui_mgr.get_ui(UIData.CONST_UI_V2_SELECT_COMMONSKILL_POP)
    if popup is not None and getattr(popup, '_local_loading_skill_token', None) is token:
        popup._local_loading_skill_token = None
        popup.close_ui()


def clear_loading(active):
    _clear_old_canvas(active)
    for binding in list(getattr(active, 'native_loadout_bindings', [])):
        _detach_loading_item(binding['item'])
    _close_loading_popup(active)


def _open_loading_popup(binding):
    import moba
    from client_data import UIData
    active, sync, item = binding['active'], binding['sync'], binding['item']
    if (getattr(item, '_local_summoner_binding', None) is not binding
            or not can_change_loading(active, sync)
            or binding['ui'] is not _loading_ui()
            or getattr(getattr(item, 'model', None), 'player_id', None) != moba.avatar.id):
        return
    existing = moba.g_ui_mgr.get_ui(UIData.CONST_UI_V2_SELECT_COMMONSKILL_POP)
    if existing is not None and getattr(existing, 'visible', False):
        return
    token = dict(active=active, sync=sync)
    active.native_loadout_popup_token = token
    # This is the original hero-selection popup and its original OK callback.
    # in_battle=True is the native selection callback route, not combat access.
    moba.g_ui_mgr.add_ui(UIData.CONST_UI_V2_SELECT_COMMONSKILL_POP,
                        withData=sync.me.get('player_skill', 901), in_battle=True,
                        _local_loading_skill_token=token)


def _bind_loading_item(item):
    import moba
    import local_native_rooms
    active = local_native_rooms.ACTIVE
    sync = getattr(moba, '_local_hero_sync', None)
    model = getattr(item, 'model', None)
    old = getattr(item, '_local_summoner_binding', None)
    own_card = model is not None and getattr(model, 'player_id', None) == getattr(moba.avatar, 'id', None)
    if (not own_card or not can_change_loading(active, sync)
            or getattr(item, 'ownerUI', None) is not _loading_ui()):
        _detach_loading_item(item)
        return
    if old and old['active'] is active and old['sync'] is sync:
        return
    _detach_loading_item(item)
    node = item.seekNode('Image_skill')
    if node is None:
        return
    from UICompClient.utils.CCTouchDelegate import CCTouchDelegate
    delegate = CCTouchDelegate(node, mgr=item)
    binding = dict(active=active, sync=sync, item=item, node=node,
                   ui=item.ownerUI, delegate=delegate,
                   touch_enabled=node.isTouchEnabled())
    item._local_summoner_binding = binding
    if not hasattr(active, 'native_loadout_bindings'):
        active.native_loadout_bindings = []
    active.native_loadout_bindings.append(binding)
    node.setTouchEnabled(True)
    delegate.addListener(2, 0.5, lambda sender, event: _open_loading_popup(binding))


def _refresh_loading_models(sync):
    ui = _loading_ui()
    vm = getattr(ui, 'viewModel', None)
    if vm is None:
        return
    from common_data import hero_skill_data
    entries = dict((p['id'], p) for p in sync.config['lineup'])
    for model in getattr(vm, 'player_models', []):
        eid = getattr(sync, 'avatar_ids', {}).get(getattr(model, 'player_id', None))
        entry = entries.get(eid)
        if entry is not None:
            skill = entry.get('player_skill', 901)
            icon = hero_skill_data.data.get((0, skill), {}).get('skill_icon', '')
            if icon:
                model.img_skill = icon


def draw_loading(active, sync):
    """Refresh native card models; never create a replacement loading UI."""
    _clear_old_canvas(active)
    # The final accepted skill can arrive together with the ready/locked flag.
    # Keep that final native icon accurate while disabling all editing.
    if _current_loading_session(active, sync):
        _refresh_loading_models(sync)
    if not can_change_loading(active, sync):
        clear_loading(active)
        return
    # Cards can finish constructing before the room adapter marks the match
    # active. Remember native items and retry here without rebuilding them.
    for item in list(getattr(_loading_ui(), '_local_summoner_items', [])):
        _bind_loading_item(item)


def enable_native_loading():
    """Use existing loading-card images and the game's original selector."""
    from client_data.ui_templates import loading, select_commonskill_pop
    from system.game_controller.GameController import LoadingState
    for name in ['LoadingScene_StateItem_Panel_item'] + [
            'LoadingScene_StateItem_Panel_item__%d' % i for i in range(1, 8)]:
        cls = getattr(loading, name)
        if getattr(cls, '_local_summoner_enabled', False):
            continue
        def wrap_update(original):
            def update(item, model):
                result = original(item, model)
                owner = item.ownerUI
                if not hasattr(owner, '_local_summoner_items'):
                    owner._local_summoner_items = []
                if item not in owner._local_summoner_items:
                    owner._local_summoner_items.append(item)
                _bind_loading_item(item)
                return result
            return update
        def wrap_destroy(original):
            def destroy(item):
                _detach_loading_item(item)
                items = getattr(item.ownerUI, '_local_summoner_items', [])
                if item in items:
                    items.remove(item)
                return original(item)
            return destroy
        cls.updateData = wrap_update(cls.updateData)
        cls.destroy = wrap_destroy(cls.destroy)
        cls._local_summoner_enabled = True
    popup_cls = select_commonskill_pop.SelectCommonskillPopScene
    if not getattr(popup_cls, '_local_summoner_enabled', False):
        original_show = popup_cls.show_ui
        def show(popup, **kwargs):
            token = kwargs.pop('_local_loading_skill_token', None)
            popup._local_loading_skill_token = token
            if token is not None:
                active, sync = token['active'], token['sync']
                if (getattr(active, 'native_loadout_popup_token', None) is not token
                        or not can_change_loading(active, sync)):
                    popup._local_loading_skill_token = None
                    return popup.close_ui()
            return original_show(popup, **kwargs)
        popup_cls.show_ui = show
        popup_cls._local_summoner_enabled = True
    if not getattr(LoadingState, '_local_summoner_enabled', False):
        original_exit = LoadingState.exit
        def leave(state):
            import local_native_rooms
            active = local_native_rooms.ACTIVE
            if active is not None:
                clear_loading(active)
            return original_exit(state)
        LoadingState.exit = leave
        LoadingState._local_summoner_enabled = True


def enable():
    enable_native_loading()
    import local_loadout
    local_loadout.enable()
    import local_battle_sync as battle
    import local_world_sync as world
    from helper import ClientUtils
    if getattr(battle.HeroSync, '_selection_loadout_enabled', False):
        return
    original_fashion = ClientUtils.get_hero_wear_fashion
    def fashion(hero_id, *args, **kwargs):
        import moba
        sync = getattr(moba, '_local_hero_sync', None)
        if sync and sync.running and sync.me['hero_id'] == hero_id:
            return sync.me.get('fashion_id', 0)
        return original_fashion(hero_id, *args, **kwargs)
    ClientUtils.get_hero_wear_fashion = fashion
    original_prepare = battle.HeroSync.prepare
    def prepare(sync, avatar):
        original_prepare(sync, avatar)
        prepare_loadout(sync, avatar)
    battle.HeroSync.prepare = prepare
    original_bind = battle.HeroSync.bind
    def bind(sync):
        result = original_bind(sync)
        if result:
            apply_lineup(sync, sync.config['lineup'])
        return result
    battle.HeroSync.bind = bind
    original_payload = battle.HeroSync.build_payload
    def payload(sync):
        value = original_payload(sync)
        if sync.config.get('loadout_sync'):
            value['loadout_revision'] = sync.config.get('loadout_revision', 1)
        return value
    battle.HeroSync.build_payload = payload
    original_apply = world.WorldSync.apply
    def apply(sync, response):
        if response.get('lineup') is not None:
            apply_lineup(sync, response['lineup'], response.get('loadout_revision', 1),
                         response.get('loadout_locked', False))
        return original_apply(sync, response)
    world.WorldSync.apply = apply
    battle.HeroSync._selection_loadout_enabled = True
