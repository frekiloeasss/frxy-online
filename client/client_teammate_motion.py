# coding: utf-8
"""R29 guest presentation for remote heroes and registered combat Monsters.

One native frame callback drives all eligible remote heroes. The original local
player driver and host authority remain unchanged. Eligible Monsters share the
existing remote callback; no second scheduler or extrapolation is introduced.
Python 2.7; bounded interpolation only, never extrapolation.
"""
import time
import math

BLEND_SECONDS = .14
HISTORY_SECONDS = .5
SNAP_DISTANCE = 40.
POSITION_EPSILON_SQUARED = .000001
NORMAL_STATES = ('IdleState', 'MoveState')
NPC_TYPES = frozenset(range(1, 16))
_VISUAL_UPDATE = None
_VISUAL_CLEAR = None


def set_visual(callback, clear=None):
    global _VISUAL_UPDATE, _VISUAL_CLEAR
    if callback is not None and not callable(callback):
        raise TypeError('visual callback must be callable')
    if clear is not None and not callable(clear):
        raise TypeError('visual clear callback must be callable')
    _VISUAL_UPDATE, _VISUAL_CLEAR = callback, clear


def _state(sync):
    state = getattr(sync, '_r28_teammate_motion', None)
    if state is None:
        state = dict(token=None, frame=None, active={}, tracked={}, npc_identity={},
                     disabled=False, error=None, entity_errors={}, visual_error=None)
        sync._r28_teammate_motion = state
    return state


def status(sync):
    state = _state(sync)
    return dict(active=state['token'] is not None, active_ids=sorted(state['active']),
        tracked_ids=sorted(state['tracked']), disabled=state['disabled'],
        error=state['error'], entity_errors=dict(state['entity_errors']),
        visual_error=state['visual_error'], driver='render-frame',
        scope='guest-remote-lineup-heroes-and-combat-monsters', shared_callback=True,
        npc_ids=sorted(eid for eid in state['tracked'] if eid in state['npc_identity']))


def _hero_candidate(sync, entity, eid):
    try:
        if (sync.host or eid == sync.me['id'] or entity is sync.moba.player
                or entity is not sync.entities.get(eid)
                or not getattr(entity, 'IsHero', False)
                or getattr(entity, 'IsSummon', False)):
            return False
        matches = [entry for entry in sync.config['lineup']
                   if sync.entities.get(entry['id']) is entity]
        return bool(len(matches) == 1 and matches[0]['id'] == eid
            and (getattr(entity, 'hero_id', None), getattr(entity, 'camp', None))
                == (matches[0]['hero_id'], matches[0]['camp']))
    except Exception:
        return False


def _integer(value):
    try:
        integers = (int, long)
    except NameError:
        integers = (int,)
    return isinstance(value, integers) and not isinstance(value, bool) and value >= 0


def _identity_index(sync):
    """Pure-read ownership counts, scoped to one no-native-call phase only."""
    try:
        entities = sync.entities
        bindings = getattr(sync, '_r29_npc_bindings', {})
        entity_counts, binding_counts = {}, {}
        for entity in entities.values():
            key = id(entity)
            entity_counts[key] = entity_counts.get(key, 0) + 1
        for binding in bindings.values():
            if isinstance(binding, dict):
                key = id(binding.get('entity'))
                binding_counts[key] = binding_counts.get(key, 0) + 1
        return dict(entities=entities, bindings=bindings, entity_counts=entity_counts,
            binding_counts=binding_counts,
            lineup_ids=frozenset(row['id'] for row in sync.config['lineup']))
    except Exception:
        # Preserve the original per-actor fresh checks on unavailable maps.
        return None


def _npc_scope(sync, entity, eid, identity_index=None):
    """Exact native combat Monster; MonsterHome is a noncombat vision proxy."""
    try:
        return bool(not sync.host and entity is not sync.moba.player
            and eid not in (identity_index['lineup_ids'] if identity_index is not None
                            else set(row['id'] for row in sync.config['lineup']))
            and type(entity).__name__ == 'Monster'
            and getattr(entity, 'IsMonster', None) is True
            and getattr(entity, 'IsHero', None) in (False, 0)
            and not getattr(entity, 'IsSummon', False)
            and getattr(entity, 'IsCombat', None) is True
            and getattr(entity, 'CU_TYPE', None) == 2
            and _integer(getattr(entity, 'type', None)) and entity.type in NPC_TYPES
            and all(getattr(entity, name, None) in (None, '', 0)
                    for name in ('host_id', 'owner_id', 'summon_id')))
    except Exception:
        return False


def _npc_candidate(sync, entity, eid, allow_dead=False, require_seed=True, identity_index=None):
    if not _npc_scope(sync, entity, eid, identity_index):
        return False
    try:
        binding = sync._r29_npc_bindings.get(eid)
        if identity_index is None:
            unique_entity = not any(key != eid and value is entity for key, value in sync.entities.items())
            unique_binding = sum(value.get('entity') is entity for value in sync._r29_npc_bindings.values()
                                 if isinstance(value, dict)) == 1
        else:
            unique_entity = (identity_index['entities'] is sync.entities
                and identity_index['entity_counts'].get(id(entity), 0) == 1)
            unique_binding = (identity_index['bindings'] is sync._r29_npc_bindings
                and identity_index['binding_counts'].get(id(entity), 0) == 1)
        if (not _integer(eid) or eid <= 0 or entity is not sync.entities.get(eid)
                or not unique_entity
                or getattr(entity, 'space', None) is not sync.space
                or sync.ids.get(entity.id) != eid or sync.space.entities.get(entity.id) is not entity
                or not isinstance(binding, dict) or binding.get('entity') is not entity
                or binding.get('native_id') != entity.id or binding.get('invalidated', False)
                or not unique_binding
                or binding.get('kind') != 'Monster'
                or not (binding.get('alive') is True or (allow_dead and binding.get('alive') is False))
                or (binding.get('hero_id'), binding.get('camp'), binding.get('type'))
                    != (entity.hero_id, entity.camp, entity.type)):
            return False
        spawn, seed, generation = (binding.get(name) for name in ('spawn_seq', 'seed_seq', 'generation'))
        return bool(all(_integer(value) for value in (spawn, seed, generation))
            and 0 < spawn <= generation <= sync.event_ack
            and ((not require_seed and seed == 0) or spawn < seed <= sync.event_ack))
    except Exception:
        return False


def _candidate(sync, entity, eid, identity_index=None):
    return _hero_candidate(sync, entity, eid) or _npc_candidate(sync, entity, eid, identity_index=identity_index)


def _npc_fingerprint(sync, entity, eid):
    return (entity, entity.id, entity.hero_id, entity.camp, entity.type,
            sync._r29_npc_bindings[eid]['generation'])


def _same_npc_identity(left, right):
    return bool(left is not None and left[0] is right[0] and left[1:] == right[1:])


def _finite(value):
    try:
        return not isinstance(value, bool) and not math.isnan(value) and not math.isinf(value)
    except (TypeError, ValueError, OverflowError):
        return False


def _npc_packet_valid(sync, entity, data, allow_dead=False, require_seed=True):
    point = data.get('position')
    return bool(_npc_candidate(sync, entity, data['id'], allow_dead=allow_dead, require_seed=require_seed)
        and (data.get('hero_id'), data.get('camp')) == (entity.hero_id, entity.camp)
        and _integer(data.get('_r29_npc_generation'))
        and data['_r29_npc_generation'] == sync._r29_npc_bindings[data['id']]['generation']
        and isinstance(point, (tuple, list)) and len(point) == 3
        and all(_finite(value) and abs(value) <= 1000000. for value in point)
        and _finite(data.get('yaw')) and abs(data['yaw']) <= 1000.
        and _finite(data.get('hp')))


def _session_valid(sync):
    try:
        return bool(sync.running and sync.bound and sync.connected and not sync.host
            and not getattr(sync, 'error', None) and not getattr(sync, 'outcome', None)
            and not getattr(sync, 'completed', False)
            and getattr(sync.moba, '_local_hero_sync', sync) is sync)
    except Exception:
        return False


def _npc_entity_valid_after_proof(sync, entity, eid):
    """Only after a fresh candidate proof, with no intervening native callback."""
    try:
        fingerprint = _state(sync)['npc_identity'].get(eid)
        return bool(getattr(entity, 'space', None) is getattr(sync, 'space', None)
            and not getattr(entity, 'isDead', False) and not getattr(entity, 'is_pool_prepare', False)
            and getattr(entity, 'hp', 1) > 0 and getattr(entity, '_model_ready', False)
            and getattr(entity, 'behavior', None) is not None
            and (fingerprint is None or _same_npc_identity(fingerprint, _npc_fingerprint(sync, entity, eid))))
    except Exception:
        return False


def _entity_valid(sync, entity, eid, identity_index=None):
    try:
        hero = _hero_candidate(sync, entity, eid)
        npc = False if hero else _npc_candidate(sync, entity, eid,
                                                identity_index=identity_index)
        valid = bool((hero or npc)
            and getattr(entity, 'space', None) is getattr(sync, 'space', None)
            and not getattr(entity, 'isDead', False)
            and not getattr(entity, 'is_pool_prepare', False)
            and getattr(entity, 'hp', 1) > 0)
        # _npc_candidate just proved exact NPC scope. The intervening work
        # only reads native fields; no movement/event/clear callback ran.
        # Keep this proof local to this call, never across a native callback.
        if valid and npc:
            fingerprint = _state(sync)['npc_identity'].get(eid)
            valid = bool(getattr(entity, '_model_ready', False)
                and getattr(entity, 'behavior', None) is not None
                and (fingerprint is None or _same_npc_identity(fingerprint, _npc_fingerprint(sync, entity, eid))))
        return valid
    except Exception:
        return False


def _native_blocked(entity):
    try:
        blocked = bool(type(getattr(entity, 'curr_state', None)).__name__ not in NORMAL_STATES
            or getattr(entity, 'transport_status', False)
            or getattr(entity, 'transport_status_locked', False))
        if not blocked and type(entity).__name__ == 'Monster':
            if getattr(entity, 'born_anim_timer', None) or getattr(entity, 'beh_timer', None):
                return True
            movable = getattr(entity, 'is_movable', None)
            allowed = movable() if callable(movable) else None
            blocked = not (allowed is True or (_integer(allowed) and allowed == 1))
        return blocked
    except Exception:
        return True


def _visual(sync, entity, moving, yaw):
    if _VISUAL_UPDATE is not None:
        try:
            _VISUAL_UPDATE(sync, entity, bool(moving), yaw)
        except Exception as error:
            _state(sync)['visual_error'] = type(error).__name__


def _clear_visual(sync, entity):
    if _VISUAL_CLEAR is not None:
        try:
            _VISUAL_CLEAR(sync, entity)
        except Exception as error:
            _state(sync)['visual_error'] = type(error).__name__


def cancel(sync, forget=False, eid=None):
    """Cancel one actor, or all actors when eid is None.

    World lifecycle events pass the actor ID. Session stop/fail/disconnect clear
    all actors. Settled graph ownership is tracked after frame segments finish.
    """
    state = getattr(sync, '_r28_teammate_motion', None)
    if state is None:
        return
    keys = list(state['tracked']) if eid is None else [eid]
    for key in keys:
        entity = state['tracked'].get(key)
        state['active'].pop(key, None)
        if forget:
            if entity is not None:
                _clear_visual(sync, entity)
            motion = sync.motion.get(key)
            if motion is not None and motion['entity'] is entity:
                sync.motion.pop(key, None)
            state['tracked'].pop(key, None)
            state['npc_identity'].pop(key, None)
        elif entity is not None and _entity_valid(sync, entity, key):
            try:
                _visual(sync, entity, False, float(entity.yaw))
            except Exception:
                pass
    if not state['active']:
        state['token'] = None
    if eid is None and forget:
        # This also clears any retained visual ownership from a previous segment.
        _clear_visual(sync, None)
        state['frame'] = None


def _disable(sync, error):
    state = _state(sync)
    cancel(sync)
    state['active'].clear()
    state['token'] = None
    _clear_visual(sync, None)
    state['disabled'], state['error'] = True, type(error).__name__


def _receive_cancel(sync, eid, forget=False):
    """Return whether cancel could have crossed a supplied native callback."""
    state = _state(sync)
    entity = state['tracked'].get(eid)
    callback = _VISUAL_CLEAR if forget else _VISUAL_UPDATE
    may_call_native = entity is not None and callback is not None
    cancel(sync, forget=forget, eid=eid)
    return may_call_native


def _npc_packet_session_valid(sync, entity, data):
    return _npc_packet_valid(sync, entity, data) and _session_valid(sync)


def _npc_full_snap_valid(sync, entity, data):
    blocked = data.get('_r29_npc_blocked_full_snap') is True
    if blocked:
        # Authority-only optimization, never an alternate early admission path.
        context = getattr(sync, '_r29_npc_blocked_full_context', None)
        value = data.get('presentation') or {}
        if (not isinstance(context, tuple) or len(context) != 5
                or not _integer(context[0]) or not _integer(context[1])
                or not _integer(context[3]) or not _integer(context[4])
                or context[3] != sync.last_tick or context[4] != sync.event_ack
                or context[0] <= sync.last_tick
                or not isinstance(context[2], dict) or context[2].get(data['id']) is not data
                or '_r27_presentation_tick' in data
                or value.get('kind') != 'Monster' or value.get('mode') != 'blocked'
                or not _integer(data.get('_r29_npc_generation'))
                or not data['_r29_npc_generation'] <= context[1] <= sync.event_ack
                or getattr(entity, 'isDead', False)
                or not _finite(getattr(entity, 'hp', None)) or entity.hp <= 0
                or not _finite(data.get('hp')) or data['hp'] <= 0):
            return False
    return bool(_npc_packet_valid(sync, entity, data, allow_dead=not blocked, require_seed=blocked)
        and _session_valid(sync) and not getattr(entity, 'is_pool_prepare', False)
        and not getattr(entity, '_is_destroyed', False)
        and getattr(entity, '_model_ready', False)
        and getattr(entity, 'behavior', None) is not None)


def _advance(sync, token, frame, now):
    state = _state(sync)
    if token is not state['token']:
        return False
    if not _session_valid(sync):
        cancel(sync, forget=True)
        return False
    if frame == state['frame']:
        return bool(state['active'])
    state['frame'] = frame
    for eid, entity in list(state['active'].items()):
        if token is not state['token']:
            return False
        if not _session_valid(sync):
            cancel(sync, forget=True)
            return False
        if state['active'].get(eid) is not entity:
            continue
        try:
            if not _entity_valid(sync, entity, eid) or _native_blocked(entity):
                cancel(sync, forget=True, eid=eid)
                continue
            motion = sync.motion.get(eid)
            if motion is None or motion['entity'] is not entity:
                cancel(sync, forget=True, eid=eid)
                continue
            if motion['duration']:
                sync.smooth_motion(motion, now)
                moving = motion.get('_r27_translating', False) and bool(motion['duration'])
                _visual(sync, entity, moving, float(entity.yaw))
            if not motion['duration'] and sync.motion.get(eid) is motion:
                cancel(sync, eid=eid)
        except Exception as error:
            # A released transform must not stop presentation of the other heroes.
            state['entity_errors'][eid] = type(error).__name__
            cancel(sync, forget=True, eid=eid)
    return bool(state['active']) and token is state['token']


def _start(sync, eid, entity):
    state = _state(sync)
    if state['disabled']:
        return False
    state['active'][eid] = entity
    if state['token'] is not None:
        return True
    import game_frame
    import game3d
    if not callable(getattr(game_frame, 'schedule_on_this_frame', None)):
        raise RuntimeError('native motion frame scheduler unavailable')
    if not callable(getattr(game3d, 'get_frame_count', None)):
        raise RuntimeError('native motion frame counter unavailable')
    token = object()
    state['token'] = token
    def tick(unused_dt):
        try:
            count = game3d.get_frame_count()
            if count is None:
                raise RuntimeError('native motion frame counter unavailable')
            return _advance(sync, token, count, time.time())
        except Exception as error:
            _disable(sync, error)
            return False
    game_frame.schedule_on_this_frame(tick, ignore_speed=True)
    return True


def receive(sync, entity, data, now=None):
    """World owns ordered ticks/barriers and seeded NPC generation validation."""
    eid = data['id']
    npc = bool(not sync.host and entity is not sync.moba.player
        and type(entity).__name__ == 'Monster'
        and ('_r29_npc_generation' in data or eid in getattr(sync, '_r29_npc_bindings', {})))
    if npc:
        state = _state(sync)
        if data.get('_r29_npc_full_snap') is True:
            valid = _npc_full_snap_valid(sync, entity, data)
            native = _receive_cancel(sync, eid, forget=True)
            if valid and native:
                valid = _npc_full_snap_valid(sync, entity, data)
            if valid:
                import math3d
                entity.transport(math3d.vector(*data['position']), float(data['yaw']))
            return True
        if not _npc_packet_session_valid(sync, entity, data):
            cancel(sync, forget=True, eid=eid)
            return True  # Never send rejected V3 NPC data into the legacy pump.
        # A native pool object can be rebound to another network ID between
        # render callbacks. Retire its old ownership before starting the new
        # actor, so old cleanup cannot send idle into the new actor's graph.
        for previous_eid, previous_entity in list(state['tracked'].items()):
            if previous_eid != eid and previous_entity is entity:
                if (_receive_cancel(sync, previous_eid, forget=True)
                        and not _npc_packet_session_valid(sync, entity, data)):
                    cancel(sync, forget=True, eid=eid)
                    return True
        identity = _npc_fingerprint(sync, entity, eid)
        if not _same_npc_identity(state['npc_identity'].get(eid), identity):
            if (_receive_cancel(sync, eid, forget=True)
                    and not _npc_packet_session_valid(sync, entity, data)):
                return True
            identity = _npc_fingerprint(sync, entity, eid)
        state['npc_identity'][eid] = identity
    # NPC scope/ownership was proved above. The intervening operations were
    # pure dictionary changes, or were followed by a fresh proof after cancel.
    if not npc and not _candidate(sync, entity, eid):
        return False
    state = _state(sync)
    if state['disabled']:
        return False
    valid = (_npc_entity_valid_after_proof(sync, entity, eid) if npc
             else _entity_valid(sync, entity, eid))
    if not valid or data.get('hp', 1) <= 0:
        cancel(sync, forget=True, eid=eid)
        return npc
    old_entity = state['tracked'].get(eid)
    if old_entity is not None and old_entity is not entity:
        native = _receive_cancel(sync, eid, forget=True) if npc else False
        if not npc:
            cancel(sync, forget=True, eid=eid)
        else:
            if native and (not _npc_packet_session_valid(sync, entity, data)
                           or not _npc_entity_valid_after_proof(sync, entity, eid)):
                return True
            state['npc_identity'][eid] = _npc_fingerprint(sync, entity, eid)
    state['tracked'][eid] = entity
    import math3d
    target, target_yaw = tuple(data['position']), float(data['yaw'])
    mode = data.get('_r27_motion_mode', (data.get('presentation') or {}).get('mode'))
    mode = mode if mode in ('walk', 'idle', 'blocked') else None
    position = entity.vectorPosition
    origin = (position.x, position.y, position.z)
    now = time.time() if now is None else now
    previous = sync.motion.get(eid)
    if previous is not None and previous['entity'] is not entity:
        previous = None
    gap = None if previous is None else now-previous.get('last_received', previous['received'])
    recent = gap is not None and 0 <= gap < HISTORY_SECONDS
    if npc and previous is not None and previous.get('_r27_mode') not in ('walk', 'idle'):
        recent = False
    distance2 = sum((a-b)**2 for a,b in zip(origin, target))
    live = _session_valid(sync)
    explicit_snap = bool(data.get('_r27_force_snap', False) or mode == 'blocked'
                         or (npc and mode not in ('walk', 'idle'))
                         or _native_blocked(entity))
    if (recent and live and not explicit_snap and previous['target'] == target
            and previous['target_yaw'] == target_yaw and distance2 < SNAP_DISTANCE**2):
        previous['last_received'], previous['_r27_mode'] = now, mode
        if previous['duration']:
            try:
                may_schedule = state['token'] is None
                _start(sync, eid, entity)
                if npc and may_schedule and (not _npc_packet_session_valid(sync, entity, data)
                        or not _npc_entity_valid_after_proof(sync, entity, eid)):
                    cancel(sync, forget=True, eid=eid)
                return True
            except Exception as error:
                _disable(sync, error)
                if npc and (not _npc_packet_session_valid(sync, entity, data)
                            or not _npc_entity_valid_after_proof(sync, entity, eid)):
                    cancel(sync, forget=True, eid=eid)
                    return True
                return False
        if sync.motion_at_target(entity, target, target_yaw):
            _visual(sync, entity, False, target_yaw)
            return True
    smooth = live and recent and not explicit_snap and distance2 < SNAP_DISTANCE**2
    duration = BLEND_SECONDS if smooth and distance2 >= POSITION_EPSILON_SQUARED else 0
    translating = (origin[0]-target[0])**2+(origin[2]-target[2])**2 >= POSITION_EPSILON_SQUARED
    if not duration:
        native = _receive_cancel(sync, eid) if npc else False
        if not npc:
            cancel(sync, eid=eid)
        elif native and (not _npc_packet_session_valid(sync, entity, data)
                         or not _npc_entity_valid_after_proof(sync, entity, eid)):
            cancel(sync, forget=True, eid=eid)
            return True
        entity.transport(math3d.vector(*target), target_yaw)
        if npc and (not _npc_packet_session_valid(sync, entity, data)
                    or not _npc_entity_valid_after_proof(sync, entity, eid)):
            cancel(sync, forget=True, eid=eid)
            return True
    sync.motion[eid] = dict(entity=entity, start=origin, target=target,
        yaw=float(entity.yaw), target_yaw=target_yaw, received=now,
        last_received=now, duration=duration, _r27_translating=translating, _r27_mode=mode)
    if npc:
        sync.motion[eid]['_r29_npc_generation'] = data['_r29_npc_generation']
    if duration:
        try:
            may_schedule = state['token'] is None
            _start(sync, eid, entity)
            if npc and may_schedule and (not _npc_packet_session_valid(sync, entity, data)
                    or not _npc_entity_valid_after_proof(sync, entity, eid)):
                cancel(sync, forget=True, eid=eid)
                return True
        except Exception as error:
            _disable(sync, error)
            if npc and (not _npc_packet_session_valid(sync, entity, data)
                        or not _npc_entity_valid_after_proof(sync, entity, eid)):
                cancel(sync, forget=True, eid=eid)
                return True
            return False
        _visual(sync, entity, translating, float(entity.yaw))
    else:
        _visual(sync, entity, False, target_yaw)
    return True


def enable():
    import local_battle_sync as battle
    cls = battle.HeroSync
    if getattr(cls, '_r29_teammate_motion_enabled', False):
        return
    if getattr(cls, '_r28_teammate_motion_enabled', False):
        raise RuntimeError('Install the R29 replacement once; do not wrap an enabled R28 driver')
    original_receive, original_smooth = cls.receive_position, cls.smooth_positions
    original_stop, original_fail, original_halt = cls.stop, cls.fail, cls.halt_remote
    def receive_position(sync, entity, data):
        if (data['id'] in getattr(sync, '_r27_skip_position_ids', ())
                and _candidate(sync, entity, data['id'])):
            return
        if not receive(sync, entity, data):
            return original_receive(sync, entity, data)
    def smooth_positions(sync, now):
        state = getattr(sync, '_r28_teammate_motion', None)
        held, token = {}, None
        if state is not None and state['token'] is not None:
            if not _session_valid(sync):
                cancel(sync, forget=True)
            else:
                token = state['token']
                identity_index = _identity_index(sync)
                for eid, entity in list(state['active'].items()):
                    if not _entity_valid(sync, entity, eid, identity_index):
                        if _receive_cancel(sync, eid, forget=True):
                            identity_index = _identity_index(sync)
                        continue
                    motion = sync.motion.pop(eid, None)
                    if motion is not None:
                        held[eid] = motion
        try:
            return original_smooth(sync, now)
        finally:
            # original_smooth may move native entities or invoke callbacks.
            # Never carry the hold-phase proof through that call.
            identity_index = _identity_index(sync) if held else None
            for eid, motion in held.items():
                if (eid not in sync.motion and state['token'] is token
                        and state['active'].get(eid) is motion['entity']
                        and _session_valid(sync) and _entity_valid(sync, motion['entity'], eid, identity_index)):
                    sync.motion[eid] = motion
    def stop(sync, *args, **kwargs):
        cancel(sync, forget=True)
        return original_stop(sync, *args, **kwargs)
    def fail(sync, *args, **kwargs):
        cancel(sync, forget=True)
        return original_fail(sync, *args, **kwargs)
    def halt_remote(sync, *args, **kwargs):
        if not sync.host:
            cancel(sync, forget=True)
        return original_halt(sync, *args, **kwargs)
    cls.receive_position, cls.smooth_positions = receive_position, smooth_positions
    cls.stop, cls.fail, cls.halt_remote = stop, fail, halt_remote
    cls._r28_teammate_motion_enabled = True
    cls._r29_teammate_motion_enabled = True
