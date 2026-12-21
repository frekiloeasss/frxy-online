# coding: utf-8
"""R29 guest Monster pose bridge; native HSM/AI/physics remain authoritative.

Simple Monster behavior plays model clips directly. Its behavior graph/cache is
not the pose witness: visual.anim_mgr.get_cur_play_anim() supplies that evidence.
"""
import time

try:
    INTEGERS = (int, long)
    STRINGS = (str, unicode)
except NameError:
    INTEGERS = (int,)
    STRINGS = (str,)

NORMAL_STATES = ('IdleState', 'MoveState')
# Build-local const_combat.py NPK14446. Type20 is a summon even when unowned.
KNOWN_MONSTER_TYPES = frozenset(range(1, 16))
DRAGON_TYPES = frozenset((3, 4))
CU_MONSTER = 2
IDLE_GRACE_SECONDS = .10
IDLE_RETRY_SECONDS = .25
MAX_IDLE_RETRIES = 3
IDLE_BURST_COOLDOWN_SECONDS = 2.0


def _integer(value):
    return isinstance(value, INTEGERS) and not isinstance(value, bool) and value > 0


def _store(sync):
    value = getattr(sync, '_r29_npc_visual', None)
    if value is None:
        value = dict(entities={}, audits={}, sent=0, errors=0, last_error=None)
        sync._r29_npc_visual = value
    return value


def _binding(sync, entity):
    matches = [(eid, binding) for eid, binding in
               (getattr(sync, '_r29_npc_bindings', None) or {}).items()
               if binding.get('entity') is entity]
    return matches[0] if len(matches) == 1 else (None, None)


def _candidate(sync, entity, eid, binding):
    if binding is None or entity is None or getattr(sync, 'host', True):
        return False
    if (not _integer(eid) or type(entity).__name__ != 'Monster'
            or binding.get('kind') != 'Monster'
            or binding.get('alive') is not True
            or binding.get('invalidated', False)
            or binding.get('native_id') != getattr(entity, 'id', None)
            or getattr(entity, 'CU_TYPE', None) != CU_MONSTER
            or getattr(entity, 'IsMonster', None) is not True
            or getattr(entity, 'IsCombat', None) is not True
            or getattr(entity, 'IsHero', None) not in (False, 0)
            or getattr(entity, 'IsSummon', False)
            or not _integer(getattr(entity, 'type', None))
            or entity.type not in KNOWN_MONSTER_TYPES
            or binding.get('type') != entity.type
            or entity is getattr(getattr(sync, 'moba', None), 'player', None)
            or any(row.get('id') == eid for row in sync.config.get('lineup', ()))
            or sync.entities.get(eid) is not entity
            or sum(other is entity for other in sync.entities.values()) != 1
            or getattr(entity, 'space', None) is not sync.space or sync.space is None
            or (getattr(entity, 'hero_id', None), getattr(entity, 'camp', None))
                != (binding.get('hero_id'), binding.get('camp'))
            or binding.get('hero_id') is None or binding.get('camp') is None
            or any(getattr(entity, key, None) not in (None, '', 0)
                   for key in ('host_id', 'owner_id', 'summon_id'))):
        return False
    ack = getattr(sync, 'event_ack', -1)
    return (all(_integer(binding.get(key)) and binding[key] <= ack
                for key in ('spawn_seq', 'seed_seq', 'generation'))
            and binding['spawn_seq'] < binding['seed_seq'])


def _same_target(entity, target):
    if target is entity:
        return True
    return bool(target is not None and getattr(entity, 'id', None) is not None
        and getattr(target, 'id', None) == entity.id
        and type(target).__name__ == 'ProxyType'
        and getattr(target, 'hero_id', None) == entity.hero_id
        and getattr(target, 'camp', None) == entity.camp
        and getattr(target, 'space', None) is entity.space
        and getattr(target, 'behavior', None) is entity.behavior
        and getattr(target, 'IsMonster', False) and not getattr(target, 'IsHero', True))


def _normal_node(node):
    return bool(isinstance(node, STRINGS) and any(
        node == prefix or node.startswith(prefix + '/')
        for prefix in ('SM0/SM_IDLE', 'SM0/SM_RUN')))


def _observe(entity):
    behavior = getattr(entity, 'behavior', None)
    mgr = getattr(getattr(entity, 'visual', None), 'anim_mgr', None)
    getter = getattr(mgr, 'get_cur_play_anim', None)
    node_getter = getattr(behavior, 'GetCurrNodeName', None)
    actual = getter() if callable(getter) and getattr(mgr, 'anim_ctrl', None) else None
    return dict(state=type(getattr(entity, 'curr_state', None)).__name__,
        simple=getattr(entity, 'use_simple_behavior', None), actual_clip=actual,
        clip_source='visual.anim_mgr.get_cur_play_anim',
        node=node_getter() if callable(node_getter) else None,
        cur_anim=getattr(behavior, 'cur_anim', None),
        curr_anim=getattr(behavior, 'curr_anim', None),
        interruptable=getattr(behavior, '_interruptable', None))


def _clips_available(entity, clips):
    mgr = getattr(getattr(entity, 'visual', None), 'anim_mgr', None)
    available = getattr(mgr, 'is_animation_available', None)
    return bool(callable(available) and available(clips['run']) and available(clips['idle']))


def _safe(entity, observed, check_available=True):
    if (getattr(entity, 'isDead', False) or getattr(entity, 'is_pool_prepare', False)
            or not getattr(entity, '_model_ready', False) or getattr(entity, 'hp', 0) <= 0):
        return 'not-alive-or-ready', None
    if observed['state'] not in NORMAL_STATES:
        return 'combat-state', None
    if (getattr(entity, 'born_anim_timer', None) or getattr(entity, 'beh_timer', None)
            or getattr(entity, 'transport_status', False)
            or getattr(entity, 'transport_status_locked', False)):
        return 'native-timed-or-transport', None
    movable = getattr(entity, 'is_movable', None)
    allowed = movable() if callable(movable) else None
    if not (allowed is True or (type(allowed) in INTEGERS and allowed == 1)):
        return 'native-movement-blocked', None
    behavior = getattr(entity, 'behavior', None)
    if (behavior is None or not _same_target(entity, getattr(behavior, 'target', None))
            or not callable(getattr(behavior, 'send_event', None))):
        return 'behavior-target-or-api', None
    if observed['interruptable'] != True or getattr(behavior, 'curr_extra_anim', None) is not None:
        return 'native-animation-locked', None
    if observed['simple'] is not True and observed['simple'] is not False:
        return 'unknown-behavior-mode', None
    if (entity.type in DRAGON_TYPES) != (observed['simple'] is False):
        return 'behavior-mode-type-mismatch', None
    if observed['simple'] is False and not _normal_node(observed['node']):
        return 'special-graph', None
    transition = getattr(behavior, 'GetTransition', None)
    replaced = getattr(behavior, 'get_replaced_anim', None)
    if not callable(transition) or not callable(replaced):
        return 'clip-mapping-api', None
    run, idle_value = transition('run'), replaced('idle')
    idle = idle_value[0] if isinstance(idle_value, (tuple, list)) and idle_value else None
    if (not isinstance(run, STRINGS) or not run or not isinstance(idle, STRINGS)
            or not idle or run == idle):
        return 'ambiguous-clip-mapping', None
    clips = dict(run=run, idle=idle)
    if check_available and not _clips_available(entity, clips):
        return 'clips-unavailable', None
    if observed['actual_clip'] not in (run, idle):
        return 'special-or-unobserved-clip', None
    return None, clips


def _audit(store, eid):
    return store['audits'].setdefault(eid, dict(sent=0, errors=0, last=None,
        last_error=None, retries=0, retry_exhaustions=0))


def _record(store, eid, entity, mode, requested, reason, before, after, event=None):
    value = dict(entity_id=eid, native_id=getattr(entity, 'id', None),
        mode=mode, requested_running=bool(requested), reason=reason,
        before=before, after=after, event=event)
    _audit(store, eid)['last'] = value
    return value


def _emit(store, eid, entity, event):
    entity.behavior.send_event(event)
    store['sent'] += 1
    _audit(store, eid)['sent'] += 1


def _failure(store, eid, error):
    message = '%s: %s' % (type(error).__name__, str(error))
    store['errors'] += 1
    store['last_error'] = message
    if eid is not None:
        item = _audit(store, eid)
        item['errors'] += 1
        item['last_error'] = message


def update(sync, entity, moving, yaw):
    """Shared-frame callback. Position/yaw/HSM/is_moving are never written."""
    store, eid = _store(sync), None
    try:
        eid, binding = _binding(sync, entity)
        if not _candidate(sync, entity, eid, binding):
            return None
        motion = sync.motion.get(eid, {})
        before = _observe(entity)
        mode = motion.get('_r27_mode')
        # Native availability resolves clip names through the animation
        # controller. An unchanged pose makes no native write; defer these
        # queries until this frame actually needs to send an event. Mapping,
        # current pose, ownership and every control guard remain fresh.
        reason, clips = _safe(entity, before, check_available=False)
        if (not getattr(sync, 'running', False) or not getattr(sync, 'connected', False)
                or getattr(sync, 'error', None) or getattr(sync, 'outcome', None)):
            reason = 'session-inactive'
        elif motion.get('_r29_npc_generation') != binding['generation']:
            reason = 'generation-unconfirmed'
        elif mode not in ('walk', 'idle'):
            reason = 'authority-blocked' if mode == 'blocked' else 'authority-missing'
        if reason is not None:
            store['entities'].pop(eid, None)
            return _record(store, eid, entity, mode, False, reason, before, before)
        record = store['entities'].get(eid)
        if (record is None or record['entity'] is not entity
                or record['behavior'] is not entity.behavior
                or record['generation'] != binding['generation']):
            record = dict(entity=entity, behavior=entity.behavior,
                generation=binding['generation'], desired=None, owned_run=False,
                last_event=None, idle_since=None, retries=0, exhausted=False, retry_after=None)
            store['entities'][eid] = record
        desired, now = bool(mode == 'walk' or moving), time.time()
        if record['last_event'] is not None and now < record['last_event']:
            record.update(last_event=now, idle_since=now, retries=0,
                          exhausted=False, retry_after=None)
        event, why = None, 'unchanged'
        if desired != record['desired']:
            if desired or record['owned_run'] or before['actual_clip'] == clips['run']:
                event = 'run' if desired else 'idle'
            record.update(desired=desired, idle_since=None, retries=0,
                          exhausted=False, retry_after=None)
        elif ((desired and mode == 'walk' and before['actual_clip'] == clips['idle'])
                or (not desired and mode == 'idle' and before['actual_clip'] == clips['run'])):
            if record['idle_since'] is None or now < record['idle_since']:
                record['idle_since'] = now
            if record['exhausted']:
                if now >= record['retry_after']:
                    record.update(retries=0, exhausted=False, retry_after=None)
                else:
                    why = 'idle-retry-cooldown'
            if not record['exhausted']:
                elapsed = now-record['idle_since']
                since_event = now-record['last_event'] if record['last_event'] is not None else None
                if elapsed >= IDLE_GRACE_SECONDS and (since_event is None or since_event >= IDLE_RETRY_SECONDS):
                    if record['retries'] < MAX_IDLE_RETRIES:
                        event = 'run' if desired else 'idle'
                        why = 'native-idle-retry' if desired else 'native-run-retry'
                        record['retries'] += 1
                    else:
                        record.update(exhausted=True, retry_after=now+IDLE_BURST_COOLDOWN_SECONDS)
                        _audit(store, eid)['retry_exhaustions'] += 1
                        why = 'idle-retry-cooldown'
        else:
            record.update(idle_since=None, retries=0, exhausted=False, retry_after=None)
        if event is not None:
            if not _clips_available(entity, clips):
                store['entities'].pop(eid, None)
                return _record(store, eid, entity, mode, False,
                    'clips-unavailable', before, before)
            # Availability queries enter the native controller. Re-prove
            # ownership and native safety after those calls before emission;
            # a released/pool-reused model cannot receive a stale event.
            current_eid, current_binding = _binding(sync, entity)
            if (current_eid != eid or current_binding is not binding
                    or not _candidate(sync, entity, eid, binding)):
                store['entities'].pop(eid, None)
                return None
            current_motion = sync.motion.get(eid, {})
            after_available = _observe(entity)
            reason, current_clips = _safe(entity, after_available, check_available=False)
            if (not getattr(sync, 'running', False) or not getattr(sync, 'connected', False)
                    or getattr(sync, 'error', None) or getattr(sync, 'outcome', None)):
                reason = 'session-inactive'
            elif (current_motion.get('_r29_npc_generation') != binding['generation']
                    or record['generation'] != binding['generation']):
                reason = 'generation-unconfirmed'
            elif current_motion.get('_r27_mode') != mode:
                reason = 'authority-changed'
            elif reason is None and current_clips != clips:
                reason = 'clip-mapping-changed'
            if reason is not None:
                store['entities'].pop(eid, None)
                return _record(store, eid, entity, mode, False,
                    reason, after_available, after_available)
            before = after_available
            if why in ('native-idle-retry', 'native-run-retry'):
                _audit(store, eid)['retries'] += 1
            _emit(store, eid, entity, event)
            record['last_event'] = now
            record['owned_run'] = event == 'run'
            if why == 'unchanged':
                why = 'updated'
        after = _observe(entity) if event is not None else before
        return _record(store, eid, entity, mode, desired, why, before, after, event)
    except Exception as error:
        _failure(store, eid, error)
        if eid is not None:
            store['entities'].pop(eid, None)
        return None


def clear(sync, entity=None):
    store = _store(sync)
    for eid, record in list(store['entities'].items()):
        if entity is not None and record['entity'] is not entity:
            continue
        del store['entities'][eid]
        target = record['entity']
        try:
            current_eid, binding = _binding(sync, target)
            if (eid != current_eid or binding is None
                    or record['generation'] != binding.get('generation')
                    or not _candidate(sync, target, eid, binding)):
                # Despawn/pool retirement can already have released the native
                # model. Forgetting ownership does not require reading it.
                _audit(store, eid)['last'] = dict(entity_id=eid, native_id=None,
                    mode=None, requested_running=False, reason='lifecycle-cleared',
                    before=None, after=None, event=None)
                continue
            before = _observe(target)
            reason, clips = _safe(target, before)
            event = None
            if (record['owned_run'] and reason is None
                    and before['actual_clip'] == clips['run']):
                _emit(store, eid, target, 'idle')
                event = 'idle'
            _record(store, eid, target, None, False, reason or 'cleared', before, _observe(target), event)
        except Exception as error:
            _failure(store, eid, error)


def status(sync, entity=None):
    store = _store(sync)
    if entity is None:
        return dict(scope='guest-monsters', sent=store['sent'], errors=store['errors'],
                    last_error=store['last_error'], tracked=len(store['entities']))
    eid, binding = _binding(sync, entity)
    available = _candidate(sync, entity, eid, binding)
    observed = _observe(entity) if available else None
    item = _audit(store, eid) if eid is not None else {}
    last = item.get('last') or {}
    reason, clips = _safe(entity, observed) if available else ('outside-scope', None)
    return dict(available=available, entity_id=eid, scope='guest-monsters',
        observed=observed, actual_clip=observed['actual_clip'] if observed else None,
        clip_source='visual.anim_mgr.get_cur_play_anim',
        running=observed['actual_clip'] == clips['run'] if clips else None,
        mode=last.get('mode'), requested_running=last.get('requested_running', False),
        reason=last.get('reason', reason), guard_reason=reason, pose_eligible=reason is None,
        authority_mode=sync.motion.get(eid, {}).get('_r27_mode') if eid is not None else None,
        sent=item.get('sent', 0),
        errors=item.get('errors', 0), last_error=item.get('last_error'),
        retries=item.get('retries', 0), retry_exhaustions=item.get('retry_exhaustions', 0),
        last=last, total_sent=store['sent'], total_errors=store['errors'])


def status_all(sync):
    return dict((eid, status(sync, binding['entity'])) for eid, binding in
                (getattr(sync, '_r29_npc_bindings', None) or {}).items())
