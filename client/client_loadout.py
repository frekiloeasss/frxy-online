# coding: utf-8
"""Native six-slot support loadouts for authenticated local accounts (Python 2.7).

Current support members already contain the combined former five-member bonus.
Every selected current member is used once; no fabricated level or multiplier.
"""
import hashlib
import json
import os
import sys
import time

DOCS = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents'
ATTRIBUTES = ('phyatt', 'magatt', 'crit', 'attack_speed', 'mhp', 'phydef', 'magdef',
              'phydef_discard', 'magdef_discard', 'phy_blood_suck', 'mag_blood_suck',
              'move_speed', 'cd_change', 'crit_damage', 'mag_value', 'blood_recovery',
              'mag_recovery', 'money_grows', 'exp_grows')
SLOT_TYPES = (4, 3, 3, 0, 1, 2)
_PREFERENCES = None
_ENABLED = False
_PATCHED_CLASSES = set()
_EFFECT_REPORTS = {}
_ERRORS = []
_COMPONENT_STATUS = {}
try:
    _UNICODE = unicode
except NameError:
    _UNICODE = str


def _items(value):
    return value.items() if hasattr(value, 'items') else []


def _mapping(value):
    if hasattr(value, 'dict'):
        return value.dict()
    return dict(_items(value))


def _plain(value):
    if hasattr(value, 'dict'):
        value = value.dict()
    if hasattr(value, 'items'):
        return dict((key, _plain(item)) for key, item in value.items())
    if isinstance(value, (list, tuple, set)):
        return [_plain(item) for item in value]
    return value


def _native_value(value):
    """Dynamic native area_map entries require typed nested containers."""
    from common.classutils import CustomMapType, CustomListType
    if isinstance(value, dict):
        return CustomMapType(dict((_native_text(key), _native_value(item)) for key, item in _items(value)))
    if isinstance(value, (list, tuple)):
        return CustomListType([_native_value(item) for item in value])
    return _native_text(value)


def _native_text(value):
    # asiocore dynamic map/list values accept Python 2 str, not unicode.
    return value.encode('utf8') if isinstance(value, _UNICODE) else value


def _initialize_component(name, function):
    try:
        function()
        _COMPONENT_STATUS[name] = dict(ok=True)
        return True
    except Exception as error:
        message = type(error).__name__ + ': ' + str(error)
        _COMPONENT_STATUS[name] = dict(ok=False, error=message)
        _ERRORS.append(name + ': ' + message)
        print('[LOCAL_LOADOUT_INIT_ERROR] ' + _ERRORS[-1])
        return False


def _tables():
    from common_data import rune_data
    return rune_data.data


def available_runes():
    return dict((int(rid), info) for rid, info in _items(_tables())
                if isinstance(rid, int) and info.get('can_use', 0)
                and not info.get('is_legacy', 0) and rid % 10 in (0, 1, 2, 3, 4))


def normalize_runes(raw, complete=True):
    available = available_runes()
    result = {}
    for raw_id, raw_count in _items(raw):
        # Reject bool and fractional counts instead of silently amplifying stats.
        if isinstance(raw_id, bool) or isinstance(raw_count, bool) or not isinstance(raw_count, int):
            raise ValueError('invalid support entry')
        rid, count = int(raw_id), int(raw_count)
        if rid not in available or count != 1:
            raise ValueError('support entry is not a current single slot')
        if rid in result:
            raise ValueError('duplicate support entry')
        result[rid] = 1
    types = [rid % 10 for rid in result]
    if any(types.count(kind) > SLOT_TYPES.count(kind) for kind in range(5)):
        raise ValueError('support slot capacity exceeded')
    if complete and sorted(types) != sorted(SLOT_TYPES):
        raise ValueError('support loadout requires all six native slots')
    return result


def default_runes(hero_id=0):
    from common_data import rune_default_plan_data, rune_hero_default_plan_data
    plan_id = rune_hero_default_plan_data.data.get(int(hero_id), {}).get('default_plan_id', 1)
    plan = rune_default_plan_data.data.get(plan_id, rune_default_plan_data.data[1])
    result = {int(plan['cheif_captain']): 1}
    for rid in plan['vice_captain']:
        result[int(rid)] = 1
    for group in plan['member']:
        # Current native plans contain one fixed full-strength member per color.
        if len(group) != 1:
            raise ValueError('unsupported native support plan shape')
        result[int(group[0])] = 1
    return normalize_runes(result)


def expanded_page(runes):
    result = dict((kind, {}) for kind in range(5))
    for rid in sorted(normalize_runes(runes)):
        group = result[rid % 10]
        group[len(group) + 1] = rid
    return result


def page_runes(page):
    result = {}
    for kind, slots in _items(page):
        for position, rid in _items(slots):
            if rid:
                if int(kind) != int(rid) % 10:
                    raise ValueError('support page color mismatch')
                result[int(rid)] = result.get(int(rid), 0) + 1
    return normalize_runes(result)


def attribute_summary(runes):
    result = dict((key, 0) for key in ATTRIBUTES)
    result.update(level=0, passive_skill_info={}, talents=set(), rune_page_name='')
    catalog = _tables()
    for rid, count in _items(runes):
        info = catalog.get(int(rid), {})
        for key in ATTRIBUTES:
            value = info.get(key, 0)
            if isinstance(value, (int, float)):
                result[key] += value * count
        if int(rid) % 10 in (3, 4):
            result['talents'].add(int(rid))
        else:
            result['level'] += count
    return result


def _account_key(avatar):
    value = str(avatar.id)
    if not isinstance(value, bytes):
        value = value.encode('utf8')
    return hashlib.sha256(value).hexdigest()


def _preferences(avatar):
    global _PREFERENCES
    if _PREFERENCES is None:
        try:
            with open(DOCS + '/local_loadout_preferences.json', 'rb') as stream:
                loaded = json.loads(stream.read())
            _PREFERENCES = loaded if loaded.get('schema') == 1 else {'schema': 1, 'accounts': {}}
        except (IOError, ValueError, AttributeError):
            _PREFERENCES = {'schema': 1, 'accounts': {}}
    return _PREFERENCES.setdefault('accounts', {}).setdefault(_account_key(avatar), {'heroes': {}, 'pages': {}})


def _save_preferences():
    path = DOCS + '/local_loadout_preferences.json'
    with open(path + '.tmp', 'wb') as stream:
        stream.write(json.dumps(_PREFERENCES).encode('utf8'))
    getattr(os, 'replace', os.rename)(path + '.tmp', path)


def _local():
    import moba
    return bool(getattr(moba, '_local_room_auth', None))


def selection_runes(hero_id):
    import moba
    avatar = moba.avatar
    plan = avatar.hero_current_custom_equip.get(int(hero_id), [])
    candidates = [plan[5]] if len(plan) > 5 else []
    candidates.append(_preferences(avatar)['heroes'].get(str(int(hero_id)), {}).get('rune_info', {}))
    for candidate in candidates:
        try:
            return normalize_runes(candidate)
        except (ValueError, TypeError):
            pass
    return default_runes(hero_id)


def runes_for_entry(entry):
    if entry.get('rune_info'):
        return normalize_runes(entry['rune_info'])
    import moba
    sync = getattr(moba, '_local_hero_sync', None)
    if sync and entry.get('id') == sync.me.get('id'):
        return selection_runes(entry['hero_id'])
    return default_runes(entry['hero_id'])


def seed_avatar(avatar):
    catalog = available_runes()
    # Ownership is separate from selected count: selected current members stay 1.
    for rid, info in _items(catalog):
        avatar.rune_sum_info[rid] = max(int(avatar.rune_sum_info.get(rid, 0)), int(info.get('limit', 1)))
    saved = _preferences(avatar)
    if not getattr(avatar, '_local_support_preferences_loaded', False):
        for hero, selection in _items(saved['heroes']):
            skill = selection.get('player_skill')
            if skill in (901, 904, 906, 908, 914, 915, 36001):
                avatar.hero_sum_skill[int(hero)] = skill
            # Restore on login, including when the bootstrap already contains a
            # valid default. Preserve all existing equipment/awake plan fields.
            plan = avatar.hero_current_custom_equip.get(int(hero), [])
            if len(plan) >= 5:
                try:
                    selected = normalize_runes(selection.get('rune_info', {}))
                    plan = list(plan)
                    while len(plan) < 6:
                        plan.append({})
                    plan[5] = selected
                    if skill in (901, 904, 906, 908, 914, 915, 36001):
                        plan[3] = skill
                    avatar.hero_current_custom_equip[int(hero)] = _native_value(plan)
                except (ValueError, TypeError):
                    pass
        for key, selection in _items(saved['pages']):
            try:
                avatar.rune_lists_info[str(int(key))] = _native_value(expanded_page(normalize_runes(selection)))
            except (ValueError, TypeError):
                pass
        avatar._local_support_preferences_loaded = True
    for page_id in range(1, max(4, int(avatar.unlock_pages)) + 1):
        key = str(page_id)
        try:
            runes = page_runes(avatar.rune_lists_info.get(key, {}))
        except (ValueError, TypeError):
            try:
                runes = normalize_runes(saved['pages'].get(key, {}))
            except (ValueError, TypeError):
                runes = default_runes()
            avatar.rune_lists_info[key] = _native_value(expanded_page(runes))
        if not avatar.rune_pages_name.get(key):
            avatar.rune_pages_name[key] = _native_text(u'\u672c\u5730\u5e94\u63f4\u56e2 %d' % page_id)
    avatar.unlock_pages = max(4, int(avatar.unlock_pages))
    return len(catalog)


def _save_hero_runes(avatar, hero_id, runes, skill=None):
    prefs = _preferences(avatar)['heroes'].setdefault(str(int(hero_id)), {})
    prefs['rune_info'] = normalize_runes(runes)
    if skill is not None:
        prefs['player_skill'] = int(skill)
    _save_preferences()


def _patch_avatar(avatar):
    cls = type(avatar)
    if getattr(cls, '_local_support_patched', False):
        return
    originals = dict((name, getattr(cls, name)) for name in
        ('get_current_custom_rune_info', 'update_current_custom_equip_list',
         'update_current_custom_rune_info', 'set_current_rune_info',
         'update_rune_to_page', 'calc_rune_skill_with_info'))

    def current(self, hero_id):
        if not _local():
            return originals['get_current_custom_rune_info'](self, hero_id)
        return selection_runes(hero_id)

    def update(self, hero_id, plan_name, equips, tags, skill, awake, runes):
        if not _local():
            return originals['update_current_custom_equip_list'](self, hero_id, plan_name, equips, tags, skill, awake, runes)
        try:
            selected = normalize_runes(runes)
        except (ValueError, TypeError):
            selected = selection_runes(hero_id)
        self.hero_current_custom_equip[int(hero_id)] = _native_value([plan_name, list(equips), list(tags), int(skill), list(awake), selected])
        self.hero_sum_skill[int(hero_id)] = int(skill)
        _save_hero_runes(self, hero_id, selected, skill)

    def update_runes(self, hero_id, runes):
        if not _local():
            return originals['update_current_custom_rune_info'](self, hero_id, runes)
        selected = normalize_runes(runes)
        plan = list(self.hero_current_custom_equip.get(int(hero_id), [u'\u6211\u7684\u65b9\u6848', [], [], self.player_skill_id, [], {}]))
        while len(plan) < 6:
            plan.append({})
        plan[5] = selected
        self.hero_current_custom_equip[int(hero_id)] = _native_value(plan)
        _save_hero_runes(self, hero_id, selected, plan[3])

    def set_current(self, hero_id):
        if not _local():
            return originals['set_current_rune_info'](self, hero_id)
        import moba
        moba.rune_info = selection_runes(hero_id)

    def save_page(self, page, page_id):
        if not _local():
            return originals['update_rune_to_page'](self, page, page_id)
        selected = page_runes(page)
        self.rune_lists_info[str(int(page_id))] = _native_value(expanded_page(selected))
        _preferences(self)['pages'][str(int(page_id))] = selected
        _save_preferences()
        self.on_update_rune_to_page(int(page_id), expanded_page(selected), 0)

    def attrs(self, runes):
        if not _local():
            return originals['calc_rune_skill_with_info'](self, runes)
        return attribute_summary(runes)

    cls.get_current_custom_rune_info = current
    cls.update_current_custom_equip_list = update
    cls.update_current_custom_rune_info = update_runes
    cls.set_current_rune_info = set_current
    cls.update_rune_to_page = save_page
    cls.calc_rune_skill_with_info = attrs
    cls._local_support_patched = True


def _entry_for_entity(entity, sync):
    aid = getattr(entity, 'avatar_id', None)
    ident = getattr(sync, 'avatar_ids', {}).get(aid)
    choices = [row for row in sync.config['lineup'] if row['id'] == ident] if ident else []
    if not choices:
        choices = [row for row in sync.config['lineup']
                   if row['hero_id'] == getattr(entity, 'hero_id', None)
                   and row['camp'] == getattr(entity, 'camp', None)]
    return choices[0] if len(choices) == 1 else None


def _native_rune_wrapper(original):
    def get_rune_info(entity, *args, **kwargs):
        import moba
        sync = getattr(moba, '_local_hero_sync', None)
        if not (_local() and sync and sync.running and getattr(entity, 'IsHero', False)
                and not getattr(entity, 'IsSummon', False)):
            return original(entity, *args, **kwargs)
        entry = _entry_for_entity(entity, sync)
        if entry is None:
            return original(entity, *args, **kwargs)
        runes = runes_for_entry(entry)
        entity.rune_info = _native_value(runes)
        # Native calc guards has_calculate_rune: never add repeated bonuses.
        entity.calc_rune_skill()
        _EFFECT_REPORTS[entry['id']] = dict(hero_id=entry['hero_id'], camp=entry['camp'],
            applied_at=time.time(), rune_info=runes,
            native_calculation=bool(getattr(entity, 'has_calculate_rune', False)))
    get_rune_info._local_support_wrapper = True
    return get_rune_info


def _patch_hero_class(cls):
    if not isinstance(cls, type):
        return False
    original = getattr(cls, 'get_rune_info', None)
    if original is None or getattr(original, '_local_support_wrapper', False):
        return False
    fn = getattr(original, 'im_func', getattr(original, '__func__', original))
    code = getattr(fn, 'func_code', getattr(fn, '__code__', None))
    filename = getattr(code, 'co_filename', '').replace('\\', '/')
    if not filename.endswith('avatarmembers/impRune.py'):
        return False
    setattr(cls, 'get_rune_info', _native_rune_wrapper(original))
    _PATCHED_CLASSES.add(id(cls))
    return True


def _install_hero_hooks():
    patched = 0
    for module in list(sys.modules.values()):
        namespace = getattr(module, '__dict__', None)
        if not isinstance(namespace, dict):
            continue
        for cls in list(namespace.values()):
            if _patch_hero_class(cls):
                patched += 1
    return patched


def _patch_factory():
    from common.EntityFactory import EntityFactory
    if getattr(EntityFactory, '_local_support_patched', False):
        return
    original = EntityFactory.create_entity
    def create(factory, entity_type, entity_id, *args, **kwargs):
        # local_battle_start reloads/assembles native components after prepare().
        # Recheck the final class immediately before its constructor, including
        # repeated add_component calls on an already-known class object.
        if _local():
            _patch_hero_class(factory.get_entity_class(entity_type))
        return original(factory, entity_type, entity_id, *args, **kwargs)
    EntityFactory.create_entity = create
    EntityFactory._local_support_patched = True


def prepare_lineup(sync):
    import moba
    seed_avatar(sync.avatar)
    _patch_avatar(sync.avatar)
    for entry in sync.config['lineup']:
        entry['rune_info'] = runes_for_entry(entry)
    moba.rune_info = runes_for_entry(sync.me)
    moba.battle_infos.setdefault('t_info', {})['rune_info'] = dict(moba.rune_info)
    infos = moba.battle_infos.get('playerinfos', {})
    lookup = dict((entry['id'], entry) for entry in sync.config['lineup'])
    for aid, info in _items(infos):
        entry = lookup.get(sync.avatar_ids.get(aid))
        if entry:
            info['rune_info'] = dict(entry['rune_info'])
    _install_hero_hooks()
    _patch_factory()
    return True


def _patch_picker():
    from ui.ViewModelImpl.hero_select_ui.HeroSelectUIViewModelImpl import HeroSelectUIViewModelImpl
    cls = HeroSelectUIViewModelImpl
    if getattr(cls, '_local_support_patched', False):
        return
    original = cls.choose_use_rune
    def choose(ui, raw):
        if not _local():
            return original(ui, raw)
        import moba
        try:
            runes = normalize_runes(raw)
        except (ValueError, TypeError):
            runes = selection_runes(ui.hero_id)
        ui.rune_info = runes
        ui.rune_icon = next(info.get('icon_path', 'v2/common/img/img_empty.png')
                            for rid, info in _items(_tables()) if rid in runes and rid % 10 == 4)
        moba.rune_info = dict(runes)
        if getattr(ui, 'is_train', False):
            moba.battle_infos.setdefault('t_info', {})['rune_info'] = dict(runes)
    cls.choose_use_rune = choose
    cls._local_support_patched = True


def _entity_loadout_audit(entity):
    """Read the rendered entity and accepted input slot without changing either."""
    result = dict(actual_fashion_id=None, actual_player_skill_id=None,
                  player_skill_slot_ids=None, player_skill_input_key=None,
                  player_skill_button_config=None, player_skill_button_tag=None,
                  player_skill_current_on_button=None,
                  loadout_audit_errors={})
    for source, target in (('fashion_id', 'actual_fashion_id'),
                           ('player_skill_id', 'actual_player_skill_id')):
        try:
            value = getattr(entity, source, None)
            if value is not None:
                if isinstance(value, bool) or not isinstance(value, (int, float)) or int(value) != value:
                    raise TypeError('native loadout id is not an integer')
                result[target] = int(value)
        except Exception as error:
            result['loadout_audit_errors'][target] = type(error).__name__
    try:
        from common_script.consts import const_sk_mgr
        key = const_sk_mgr.INPUT_KEY_PSKILL
        result['player_skill_input_key'] = int(key)
        raw = entity.input_mgr.get_skill_on_btn(key)
        if hasattr(raw, 'list'):
            raw = raw.list()
        if not isinstance(raw, (list, tuple)):
            raise TypeError('native player skill slot is not a list')
        skills = []
        for sid in raw:
            if isinstance(sid, bool) or not isinstance(sid, (int, float)) or int(sid) != sid:
                raise TypeError('native slot skill is not an integer')
            skills.append(int(sid))
        result['player_skill_slot_ids'] = skills
    except Exception as error:
        result['loadout_audit_errors']['player_skill_slot_ids'] = type(error).__name__
    key = result['player_skill_input_key']
    if key is None:
        return result
    # get_skill_on_btn enumerates every transition candidate (14 in this build).
    # These three manager maps describe the registered/current playable skill.
    for source, target in (('button_tag', 'player_skill_button_tag'),
                           ('skill_on_btn', 'player_skill_current_on_button')):
        try:
            value = getattr(entity.sk_mgr, source).get(key)
            if value is not None:
                if isinstance(value, bool) or not isinstance(value, (int, float)) or int(value) != value:
                    raise TypeError('native current skill is not an integer')
                result[target] = int(value)
        except Exception as error:
            result['loadout_audit_errors'][target] = type(error).__name__
    try:
        config = entity.sk_mgr.skill_btns.get(key)
        if config is not None:
            if hasattr(config, 'list'):
                config = config.list()
            if not isinstance(config, (list, tuple)) or len(config) != 2:
                raise TypeError('native registered skill config has wrong shape')
            level, ids = config
            if isinstance(level, bool) or not isinstance(level, (int,float)) or int(level) != level:
                raise TypeError('native skill level is not an integer')
            if hasattr(ids, 'list'):
                ids = ids.list()
            if not isinstance(ids, (list,tuple)):
                raise TypeError('native registered skill ids are not a list')
            selected = []
            for sid in ids:
                if isinstance(sid, bool) or not isinstance(sid, (int,float)) or int(sid) != sid:
                    raise TypeError('native registered skill id is not an integer')
                selected.append(int(sid))
            result['player_skill_button_config'] = [int(level), selected]
    except Exception as error:
        result['loadout_audit_errors']['player_skill_button_config'] = type(error).__name__
    return result


def state():
    import moba
    avatar = moba.avatar
    catalog = available_runes()
    owned = [rid for rid in catalog if int(avatar.get_rune_num(rid)) > 0]
    full_stock = [rid for rid, info in _items(catalog)
                  if int(avatar.get_rune_num(rid)) >= int(info.get('limit', 1))]
    selected = selection_runes(getattr(avatar, 'hero_id', 0) or 8)
    attrs = attribute_summary(selected)
    attrs.pop('talents', None)
    result = dict(schema=1, captured_at=time.time(), module='local-loadout-r26',
        initialization_ok=bool(_COMPONENT_STATUS) and all(value['ok'] for value in _COMPONENT_STATUS.values()),
        component_status=dict(_COMPONENT_STATUS),
        native_format='six_slots_fixed_strength', current_support_count=len(catalog),
        owned_support_count=len(owned), full_stock_support_count=len(full_stock),
        missing_support_ids=sorted(set(catalog)-set(owned)),
        selected_rune_info=selected, selected_slot_count=sum(selected.values()),
        selected_attributes=attrs, native_default_page=expanded_page(default_runes()),
        pages=dict((str(p), _plain(v)) for p,v in _items(avatar.rune_lists_info)),
        player_skill=int(avatar.player_skill_id), hero_hook_count=len(_PATCHED_CLASSES),
        errors=list(_ERRORS[-8:]), heroes=[])
    sync = getattr(moba, '_local_hero_sync', None)
    if sync and getattr(sync, 'bound', False):
        for ident, entity in _items(getattr(sync, 'entities', {})):
            entry = _entry_for_entity(entity, sync)
            if not entry:
                continue
            expected = sorted(skill for rid in runes_for_entry(entry)
                              for skill in _tables()[rid].get('passive_skill', ()))
            native = getattr(getattr(entity, 'passive_mgr', None), 'skills', {})
            active = sorted(set(int(getattr(skill, 'sid', -1)) for _,skill in _items(native)
                                if getattr(skill, 'is_rune', False)))
            hero = dict(hero_id=entry['hero_id'], camp=entry['camp'],
                rune_info=_mapping(getattr(entity, 'rune_info', {})),
                expected_passive_ids=expected, native_rune_passive_ids=active,
                missing_passive_ids=sorted(set(expected)-set(active)),
                native_calculation=bool(getattr(entity, 'has_calculate_rune', False)),
                effect_hook_seen=ident in _EFFECT_REPORTS,
                actual_attributes=dict((key, value) for key in ATTRIBUTES
                    for value in [getattr(entity, key, None)] if isinstance(value, (int,float))))
            hero.update(_entity_loadout_audit(entity))
            hero['player_skill'] = hero['actual_player_skill_id']
            result['heroes'].append(hero)
    return result


def write_state():
    path = DOCS + '/local_loadout_state.json'
    with open(path + '.tmp', 'wb') as stream:
        stream.write(json.dumps(state()).encode('utf8'))
    getattr(os, 'replace', os.rename)(path + '.tmp', path)


def enable():
    global _ENABLED
    import moba
    if not getattr(moba, 'avatar', None):
        moba.callback(1, enable)
        return
    if not _local():
        return
    # Keep basic room installation usable when a support-specific native
    # interface fails. Every failure is reported explicitly; prepare_lineup
    # still performs required setup without swallowing exceptions before battle.
    _initialize_component('seed_avatar', lambda: seed_avatar(moba.avatar))
    _initialize_component('avatar_hooks', lambda: _patch_avatar(moba.avatar))
    _initialize_component('picker_hooks', _patch_picker)
    _initialize_component('hero_hooks', _install_hero_hooks)
    _initialize_component('factory_hook', _patch_factory)
    if _ENABLED:
        return
    _ENABLED = True
    def report():
        try:
            if moba.avatar and _local():
                write_state()
        except Exception as error:
            _ERRORS.append(type(error).__name__ + ': ' + str(error))
            print('[LOCAL_LOADOUT_STATE_ERROR] ' + _ERRORS[-1])
        moba.callback(3, report)
    moba.callback(1, report)
