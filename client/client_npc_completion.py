# coding: utf-8
"""Ordered replica completion of a proven finished ordinary Monster attack.

Uses the build's native idle event handler. Never writes HSM, flags, transforms,
debuff bits, ACK, full-state proofs or movement metadata. Python2.7.
"""
import math
import time

try:
    INTEGERS = (int, long)
    STRINGS = (str, unicode)
except NameError:
    INTEGERS = (int,)
    STRINGS = (str,)

ORDINARY_TYPES = frozenset((1, 2, 5, 6, 7, 8, 9, 10, 13))
MAX_AUDIT = 128


def _integer(value):
    return isinstance(value, INTEGERS) and not isinstance(value, bool) and value >= 0


def _number(value):
    return (isinstance(value, INTEGERS + (float,)) and not isinstance(value, bool)
            and not math.isnan(value) and not math.isinf(value) and 0 < value < 1e12)


def _bool(value):
    if value is True or (type(value) in INTEGERS and value == 1):
        return True
    if value is False or (type(value) in INTEGERS and value == 0):
        return False
    return None


def _state(sync):
    result = getattr(sync, '_r29_npc_completion', None)
    if result is None:
        result = dict(skills={}, attempts={})
        sync._r29_npc_completion = result
    if not hasattr(sync, '_r29_npc_completion_audit'):
        sync._r29_npc_completion_audit = dict(attempted=0, completed=0,
            transitioned=0, refused=0, errors=0, skipped={}, events=[])
    return result


def _skip(sync, reason):
    _state(sync)
    values = sync._r29_npc_completion_audit['skipped']
    values[reason] = values.get(reason, 0) + 1
    return False


def _record(sync, value):
    audit = sync._r29_npc_completion_audit
    audit['events'].append(value)
    if len(audit['events']) > MAX_AUDIT:
        del audit['events'][:-MAX_AUDIT]


def _clip(entity):
    mgr = getattr(getattr(entity, 'visual', None), 'anim_mgr', None)
    getter = getattr(mgr, 'get_cur_play_anim', None)
    if not getattr(mgr, 'anim_ctrl', None) or not callable(getter):
        return None
    return getter()


def _same_target(entity, target):
    return bool(target is entity or (target is not None
        and getattr(target, 'id', None) == entity.id
        and getattr(target, 'hero_id', None) == entity.hero_id
        and getattr(target, 'camp', None) == entity.camp
        and getattr(target, 'space', None) is entity.space
        and getattr(target, 'behavior', None) is entity.behavior
        and getattr(target, 'IsMonster', False) and not getattr(target, 'IsHero', True)))


def _proof(sync, entity, data, frame):
    meta = data.get('presentation') if isinstance(data, dict) else None
    if (not isinstance(meta, dict) or meta.get('mode') not in ('walk', 'idle')
            or meta.get('kind') != 'Monster' or type(entity).__name__ != 'Monster'
            or not isinstance(frame, dict)):
        return 'full-row-scope', None
    import local_presentation as presentation
    if (sync.host or not sync.running or not sync.bound or not sync.connected
            or sync.error or sync.outcome):
        return 'session', None
    # Original full application has validated the complete frame. Revalidate
    # header/current row freshly on every proof, including after native code,
    # without repeating all other actors' schema work for each completion.
    proof_frame = dict(frame)
    proof_frame['entities'] = [data]
    header = presentation.metadata(proof_frame)
    tick, seq = frame.get('tick'), frame.get('event_seq')
    if (not header or header.get('version') != 3 or not _integer(tick) or tick <= 0
            or not _integer(seq) or seq != sync.event_ack or sync.last_tick != tick
            or not isinstance(meta, dict) or meta.get('mode') not in ('walk', 'idle')
            or meta.get('kind') != 'Monster' or meta.get('barrier', seq+1) > seq):
        return 'full-checkpoint', None
    eid = data.get('id')
    binding = (getattr(sync, '_r29_npc_bindings', None) or {}).get(eid)
    if (binding is None or binding.get('entity') is not entity
            or binding.get('kind') != 'Monster' or binding.get('alive') is not True
            or binding.get('invalidated', False)
            or binding.get('native_id') != getattr(entity, 'id', None)
            or type(entity).__name__ != 'Monster'
            or getattr(entity, 'CU_TYPE', None) != 2
            or getattr(entity, 'IsHero', True) or getattr(entity, 'IsSummon', False)
            or getattr(entity, 'IsMonster', False) is not True
            or getattr(entity, 'IsCombat', False) is not True
            or getattr(entity, 'type', None) not in ORDINARY_TYPES
            or binding.get('type') != entity.type
            or getattr(entity, 'use_simple_behavior', None) is not True
            or entity is sync.moba.player
            or any(row.get('id') == eid for row in sync.config.get('lineup', ()))
            or presentation._identity(sync, data) is not entity):
        return 'identity-or-scope', None
    if (getattr(sync, '_r27_presentation_full_entities', {}).get(eid) is not entity
            or getattr(sync, '_r27_presentation_full_epochs', {}).get(eid) != meta.get('epoch')
            or getattr(sync, '_r29_npc_full_generations', {}).get(eid) != meta.get('generation')
            or binding.get('generation') != meta.get('generation')
            or not _number(data.get('hp')) or getattr(entity, 'hp', None) != data['hp']
            or getattr(sync, '_r28_presentation_full_hp', {}).get(eid) != data['hp']):
        return 'full-entity-epoch-generation-hp', None
    return None, binding


def _guards(entity):
    from common_script.consts import const_combat
    if (getattr(entity, 'isDead', False) or getattr(entity, 'is_pool_prepare', False)
            or not getattr(entity, '_model_ready', False) or not _number(getattr(entity, 'hp', None))
            or getattr(entity, 'born_anim_timer', None) or getattr(entity, 'beh_timer', None)
            or getattr(entity, 'transport_status', False) or getattr(entity, 'transport_status_locked', False)):
        return 'lifecycle-or-timed-state', None
    current = getattr(entity, 'curr_state', None)
    if type(current).__name__ != 'ClientAttackState':
        return 'not-old-attack', None
    flag = getattr(entity, 'get_curr_state_flag', None)
    if (not callable(flag) or flag() != const_combat.CMBT_ST_ATK
            or getattr(current, 'STATUS', None) != const_combat.CMBT_ST_ATK):
        return 'native-state-flag', None
    for key in ('host_id', 'owner_id', 'summon_id'):
        if getattr(entity, key, None) not in (None, '', 0):
            return 'owned', None
    # Read the actual native movability branches independently. Attack's false
    # return alone cannot be used to ignore an offset or a debuff lock.
    offset, movable = getattr(entity, 'is_in_offset', None), getattr(entity, 'is_movable', None)
    state_movable = getattr(current, 'is_movable', None)
    endure = getattr(entity, 'get_endure_state', None)
    debuff = getattr(entity, 'debuff', None)
    lock = getattr(debuff, 'move_lock', None)
    if not all(callable(fn) for fn in (offset, movable, state_movable, endure, lock)):
        return 'native-control-api', None
    if (offset() or getattr(entity, 'action', True) or getattr(entity, 'local_move', True)):
        return 'offset-action-local', None
    lock_value, endure_value = lock(), bool(endure())
    # Stricter than native movement's endure override: completion never uses
    # endure as permission to bypass any existing move-lock source.
    if _bool(lock_value) is not False:
        return 'debuff-move-lock', None
    native_allowed, state_allowed = _bool(movable()), _bool(state_movable())
    if native_allowed is None or state_allowed is None or native_allowed != state_allowed:
        return 'other-native-movement-block', None
    behavior = getattr(entity, 'behavior', None)
    if (behavior is None or not _same_target(entity, getattr(behavior, 'target', None))
            or _bool(getattr(behavior, '_interruptable', None)) is not True
            or getattr(behavior, 'curr_extra_anim', None) is not None):
        return 'native-animation-lock', None
    event = getattr(current, 'atk_behavior', None)
    transition = getattr(behavior, 'GetTransition', None)
    replaced = getattr(behavior, 'get_replaced_anim', None)
    if (not isinstance(event, STRINGS) or not event.startswith('atk.b')
            or not callable(transition) or not callable(replaced)):
        return 'unknown-attack-event', None
    actual, expected = _clip(entity), transition(event)
    idle_value = replaced('idle')
    idle = idle_value[0] if isinstance(idle_value, (tuple, list)) and idle_value else None
    if (not isinstance(actual, STRINGS) or not actual or actual != expected
            or not isinstance(idle, STRINGS) or not idle or idle == actual):
        return 'unknown-actual-attack-clip', None
    handler = getattr(entity, 'event_handler_idle', None)
    function = getattr(handler, 'im_func', getattr(handler, '__func__', handler))
    code = getattr(function, 'func_code', getattr(function, '__code__', None))
    filename = getattr(code, 'co_filename', '').replace('\\', '/')
    if (not callable(handler) or getattr(function, '__name__', None) != 'event_handler_idle'
            or not filename.endswith('entities/client/Monster.py')):
        return 'unknown-native-idle-handler', None
    return None, dict(state=current, behavior=behavior, handler=handler, actual=actual,
        idle=idle, native_movable=native_allowed, state_movable=state_allowed,
        move_lock=lock_value, endure=endure_value,
        skill_id=getattr(current, 'skill_id', None), skill_ident=getattr(current, 'skill_ident', None))


def finish_authoritative_attack(sync, entity, data, frame):
    state = _state(sync)
    reason, binding = _proof(sync, entity, data, frame)
    if reason:
        return _skip(sync, reason)
    reason, info = _guards(entity)
    if reason:
        return _skip(sync, reason)
    eid, meta = data['id'], data['presentation']
    skill = state['skills'].get(eid)
    if (skill is None or skill['entity'] is not entity
            or skill['generation'] != binding['generation']
            or skill['seq'] > frame['event_seq'] or skill['state'] is not info['state']
            or (skill['skill_id'], skill['skill_ident']) != (info['skill_id'], info['skill_ident'])):
        return _skip(sync, 'unknown-or-new-attack')
    # The getters above are native read-only APIs; still re-check the exact
    # checkpoint and active attack/control immediately before the native event.
    reason, fresh = _proof(sync, entity, data, frame)
    if (reason or fresh['generation'] != binding['generation']
            or entity.curr_state is not info['state'] or entity.behavior is not info['behavior']
            or (getattr(entity.curr_state, 'skill_id', None), getattr(entity.curr_state, 'skill_ident', None))
                != (info['skill_id'], info['skill_ident'])
            or entity.is_in_offset() or entity.action or entity.local_move
            or _bool(entity.debuff.move_lock()) is not False):
        return _skip(sync, 'proof-or-control-changed-before-native')
    token = (binding['generation'], frame['tick'], info['skill_id'], info['skill_ident'])
    if state['attempts'].get(eid) == token:
        return _skip(sync, 'already-attempted')
    # This token is written before calling native code to prevent reentrant
    # full-wrapper calls from completing the same old attack twice.
    state['attempts'][eid] = token
    audit = sync._r29_npc_completion_audit
    audit['attempted'] += 1
    row = dict(eid=eid, generation=binding['generation'], tick=frame['tick'],
        seq=frame['event_seq'], ack=sync.event_ack, skill_seq=skill['seq'],
        skill_id=info['skill_id'], skill_ident=info['skill_ident'],
        before=dict(state=type(entity.curr_state).__name__, actual_clip=info['actual'],
                    native_movable=info['native_movable'], move_lock=info['move_lock'], endure=info['endure']),
        after=None, reason='native-pending', time=time.time())
    try:
        # Native Monster override retains its behavior timer guard, then native
        # EventHandlerMember invokes normal Attack.leave -> Idle.enter cleanup.
        info['handler'](entity.visual.model, info['actual'], 'idle')
        row['after'] = dict(state=type(getattr(entity, 'curr_state', None)).__name__,
            actual_clip=_clip(entity), move_lock=entity.debuff.move_lock(),
            native_movable=bool(entity.is_movable()))
        reason, fresh = _proof(sync, entity, data, frame)
        if reason or fresh['generation'] != row['generation'] or entity.behavior is not info['behavior']:
            row['reason'] = 'native-callback-changed-proof'
        elif row['after']['state'] != 'IdleState':
            row['reason'] = 'native-refused-or-new-state'
        elif (entity.is_in_offset() or entity.action or entity.local_move
                or _bool(entity.debuff.move_lock()) is not False or not entity.is_movable()):
            row['reason'] = 'native-callback-new-control'
        elif row['after']['actual_clip'] != info['idle']:
            row['reason'] = 'native-pose-pending'
        else:
            row['reason'] = 'native-completed'
            audit['completed'] += 1
            state['skills'].pop(eid, None)
            state['attempts'].pop(eid, None)
        if row['after']['state'] == 'IdleState':
            audit['transitioned'] += 1
        if row['reason'] != 'native-completed':
            audit['refused'] += 1
        _record(sync, row)
        return row['reason'] == 'native-completed'
    except Exception as error:
        audit['errors'] += 1
        row['reason'] = 'native-error'
        row['error'] = '%s: %s' % (type(error).__name__, str(error))
        _record(sync, row)
        raise


def enable():
    import local_world_sync as world
    cls = world.WorldSync
    if getattr(cls, '_r29_completion_enabled', False):
        return
    original_event, original_full = cls.apply_event, cls.apply_guest_snapshot
    def apply_event(sync, event):
        result = original_event(sync, event)
        if result and not sync.host and event.get('kind') in ('death', 'despawn', 'revive'):
            existing = getattr(sync, '_r29_npc_completion', None)
            if existing is not None:
                existing['skills'].pop(event.get('actor'), None)
                existing['attempts'].pop(event.get('actor'), None)
        if result and not sync.host and event.get('kind') == 'skill':
            binding = (getattr(sync, '_r29_npc_bindings', None) or {}).get(event.get('actor'))
            entity = sync.entities.get(event.get('actor'))
            if binding and binding.get('entity') is entity and type(entity).__name__ == 'Monster':
                current = getattr(entity, 'curr_state', None)
                if type(current).__name__ == 'ClientAttackState':
                    _state(sync)['skills'][event['actor']] = dict(entity=entity,
                        generation=binding['generation'], seq=event['seq'], state=current,
                        skill_id=getattr(current, 'skill_id', None),
                        skill_ident=getattr(current, 'skill_ident', None))
        return result
    def apply_guest_snapshot(sync, frame):
        before_tick, before_ack = sync.last_tick, sync.event_ack
        result = original_full(sync, frame)
        if (not sync.host and frame and _integer(frame.get('tick'))
                and before_tick < frame['tick'] == sync.last_tick
                and frame.get('event_seq') == before_ack == sync.event_ack):
            for data in frame.get('entities', ()):
                meta = data.get('presentation') if isinstance(data, dict) else None
                if (not isinstance(meta, dict) or meta.get('kind') != 'Monster'
                        or meta.get('mode') not in ('walk', 'idle')):
                    continue
                entity = sync.entities.get(data.get('id'))
                if (type(entity).__name__ == 'Monster'
                        and type(getattr(entity, 'curr_state', None)).__name__ == 'ClientAttackState'):
                    finish_authoritative_attack(sync, entity, data, frame)
        return result
    cls.apply_event, cls.apply_guest_snapshot = apply_event, apply_guest_snapshot
    cls._r29_completion_enabled = True
