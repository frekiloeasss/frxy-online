# coding: utf-8
"""Native animation graph bridge for all guest-side lineup heroes (Python 2.7).

Positions belong to local_teammate_motion. Only the native graph's run/idle
events are emitted here; combat HSM, is_moving, physics and authority stay native.
"""
import time

_NORMAL_STATES = ('IdleState', 'MoveState')
IDLE_GRACE_SECONDS = .10
IDLE_RETRY_SECONDS = .25
MAX_IDLE_RETRIES = 3
IDLE_BURST_COOLDOWN_SECONDS = 2.0


def _store(sync):
    state = getattr(sync, '_r28_movement_visual', None)
    if state is None:
        state = {'entities': {}, 'audits': {}, 'sent': 0, 'errors': 0,
                 'last_error': None, 'last': None}
        sync._r28_movement_visual = state
    return state


def _entry(sync, entity):
    """Resolve protocol actor ID by the bound lineup object, never native id."""
    if entity is None:
        return None
    config = getattr(sync, 'config', None) or {}
    matches = [row for row in config.get('lineup', ())
               if sync.entities.get(row.get('id')) is entity]
    return matches[0] if len(matches) == 1 else None


def _candidate(sync, entity, entry=None):
    entry = _entry(sync, entity) if entry is None else entry
    return bool(entry is not None and not sync.host
                and entry['id'] != sync.me['id']
                and entity is not sync.moba.player
                and getattr(entity, 'space', None) is getattr(sync, 'space', None)
                and getattr(entity, 'space', None) is not None
                and getattr(entity, 'hero_id', None) == entry.get('hero_id')
                and getattr(entity, 'camp', None) == entry.get('camp')
                and getattr(entity, 'hero_id', None) is not None
                and getattr(entity, 'camp', None) is not None
                and getattr(entity, 'IsHero', False)
                and not getattr(entity, 'IsSummon', False))


def _same_target(entity, target):
    if target is entity:
        return True
    if target is None:
        return False
    native_id = getattr(entity, 'id', None)
    hero_id = getattr(entity, 'hero_id', None)
    camp = getattr(entity, 'camp', None)
    space = getattr(entity, 'space', None)
    return bool(native_id is not None and hero_id is not None
                and camp is not None and space is not None
                and getattr(target, 'id', None) == native_id
                and getattr(target, 'hero_id', None) == hero_id
                and getattr(target, 'camp', None) == camp
                and getattr(target, 'space', None) is space
                and getattr(target, 'IsHero', False)
                and not getattr(target, 'IsSummon', False)
                and getattr(target, 'behavior', None) is entity.behavior)


def _observe(entity):
    behavior = getattr(entity, 'behavior', None)
    current = getattr(entity, 'curr_state', None)
    node = None
    if behavior is not None:
        getter = getattr(behavior, 'GetCurrNodeName', None)
        if callable(getter):
            node = getter()
    return {'state': type(current).__name__ if current is not None else None,
            'is_moving': getattr(entity, 'is_moving', None),
            'cur_anim': getattr(behavior, 'cur_anim', None),
            'curr_anim': getattr(behavior, 'curr_anim', None),
            'node': node,
            'running': bool(node and (node == 'SM0/SM_RUN' or node.startswith('SM0/SM_RUN/'))),
            'interruptable': getattr(behavior, '_interruptable', None)}


def _safe(entity, observed):
    if (getattr(entity, 'isDead', False)
            or getattr(entity, 'is_pool_prepare', False)
            or getattr(entity, 'hp', 0) <= 0):
        return 'not-alive'
    # PrepareState shares the IDLE status flag in this native build.
    if observed['state'] not in _NORMAL_STATES:
        return 'combat-state'
    behavior = getattr(entity, 'behavior', None)
    if behavior is None or not _same_target(entity, getattr(behavior, 'target', None)):
        return 'behavior-target'
    if not callable(getattr(behavior, 'send_event', None)):
        return 'behavior-api'
    # Numeric 1 is used by native animation events. -1 is replay, not permission.
    if observed['interruptable'] != True:
        return 'uninterruptible'
    if getattr(behavior, 'curr_extra_anim', None) is not None:
        return 'extra-animation'
    node = observed['node']
    if not node or not (node.startswith('SM0/SM_IDLE')
                        or node.startswith('SM0/SM_RUN')):
        return 'animation-state'
    return None


def _audit(state, eid):
    return state['audits'].setdefault(eid,
        {'sent': 0, 'errors': 0, 'last_error': None, 'last': None,
         'idle_retries': 0, 'idle_retry_exhaustions': 0})


def _record(state, eid, entity, event, reason, before, after, requested, mode):
    entry = {'entity_id': eid, 'native_id': entity.id,
             'event': event, 'reason': reason, 'mode': mode,
             'before': before, 'after': after,
             'requested_running': bool(requested)}
    _audit(state, eid)['last'] = entry
    state['last'] = entry
    return entry


def _emit(state, eid, entity, event):
    entity.behavior.send_event(event)
    state['sent'] += 1
    _audit(state, eid)['sent'] += 1


def _failure(state, eid, error):
    message = '%s: %s' % (type(error).__name__, str(error))
    state['errors'] += 1
    state['last_error'] = message
    if eid is not None:
        audit = _audit(state, eid)
        audit['errors'] += 1
        audit['last_error'] = message


def update(sync, entity, moving, yaw):
    """Frame callback; mode comes only from accepted authority metadata."""
    state, eid = _store(sync), None
    try:
        entry = _entry(sync, entity)
        eid = entry['id'] if entry is not None else None
        if not _candidate(sync, entity, entry):
            return None
        record = state['entities'].get(eid)
        if (record is not None and (record['entity'] is not entity
                or record['behavior'] is not getattr(entity, 'behavior', None))):
            del state['entities'][eid]
            record = None
        before = _observe(entity)
        mode = sync.motion.get(eid, {}).get('_r27_mode')
        reason = _safe(entity, before)
        if mode not in ('walk', 'idle'):
            reason = 'authority-blocked' if mode == 'blocked' else 'authority-missing'
        if reason is not None:
            state['entities'].pop(eid, None)
            return _record(state, eid, entity, None, reason, before, before, False, mode)
        desired = bool(mode == 'walk' or moving)
        now = time.time()
        if record is None:
            record = {'entity': entity, 'behavior': entity.behavior,
                      'owned_run': False, 'desired': None,
                      'last_event_at': None, 'idle_since': None,
                      'idle_retries': 0, 'idle_retry_exhausted': False,
                      'idle_retry_after': None}
            state['entities'][eid] = record
        event = None
        result_reason = 'unchanged'
        if desired != record['desired']:
            if desired or record['owned_run']:
                event = 'run' if desired else 'idle'
                _emit(state, eid, entity, event)
                record['owned_run'] = desired
                record['last_event_at'] = now
                result_reason = 'updated'
            record['desired'] = desired
            record['idle_since'] = None
            record['idle_retries'] = 0
            record['idle_retry_exhausted'] = False
            record['idle_retry_after'] = None
        elif desired and mode == 'walk' and before['node'].startswith('SM0/SM_IDLE'):
            # An accepted run can be overwritten by a later native graph Reset
            # (observed during hero33 initialization). Cache intent alone is
            # insufficient. Reconcile only a safe normal idle graph, never a
            # cast/control/death node, and bound both retry rate and count.
            last_event = record['last_event_at']
            if last_event is not None and now < last_event:
                record['last_event_at'] = now
                record['idle_since'] = now
                if record['idle_retry_exhausted']:
                    record['idle_retry_after'] = now+IDLE_BURST_COOLDOWN_SECONDS
            if record['idle_since'] is None or now < record['idle_since']:
                record['idle_since'] = now
            idle_age = now-record['idle_since']
            event_age = now-record['last_event_at'] if record['last_event_at'] is not None else IDLE_RETRY_SECONDS
            if (record['idle_retry_exhausted'] and record['idle_retry_after'] is not None
                    and now >= record['idle_retry_after']):
                record['idle_retries'] = 0
                record['idle_retry_exhausted'] = False
                record['idle_retry_after'] = None
            if record['idle_retries'] >= MAX_IDLE_RETRIES:
                if event_age >= IDLE_RETRY_SECONDS:
                    if not record['idle_retry_exhausted']:
                        _audit(state, eid)['idle_retry_exhaustions'] += 1
                        record['idle_retry_after'] = now+IDLE_BURST_COOLDOWN_SECONDS
                        result_reason = 'native-idle-retry-exhausted'
                    else:
                        result_reason = 'native-idle-retry-cooldown'
                    record['idle_retry_exhausted'] = True
                else:
                    result_reason = 'waiting-native-idle'
            elif idle_age >= IDLE_GRACE_SECONDS and event_age >= IDLE_RETRY_SECONDS:
                event = 'run'
                _emit(state, eid, entity, event)
                record['last_event_at'] = now
                record['idle_retries'] += 1
                _audit(state, eid)['idle_retries'] += 1
                result_reason = 'native-idle-retry'
            else:
                result_reason = 'waiting-native-idle'
        else:
            record['idle_since'] = None
            record['idle_retries'] = 0
            record['idle_retry_exhausted'] = False
            record['idle_retry_after'] = None
        after = _observe(entity)
        if result_reason == 'native-idle-retry' and after['running']:
            result_reason = 'native-idle-recovered'
            record['idle_since'] = None
            record['idle_retries'] = 0
            record['idle_retry_exhausted'] = False
            record['idle_retry_after'] = None
        return _record(state, eid, entity, event, result_reason,
                       before, after, desired, mode)
    except Exception as error:
        _failure(state, eid, error)
        raise


def clear(sync, entity=None):
    """Clear one actor or the whole match; never idle a combat/authority owner."""
    state = _store(sync)
    keys = [eid for eid, record in state['entities'].items()
            if entity is None or record['entity'] is entity]
    results, first_error = [], None
    for eid in keys:
        record = state['entities'].pop(eid, None)
        if record is None:
            continue
        target = record['entity']
        try:
            before = _observe(target)
            entry = _entry(sync, target)
            reason = _safe(target, before)
            if not _candidate(sync, target, entry):
                reason = 'no-longer-presentation-owner'
            event = None
            if (record['owned_run'] and reason is None
                    and getattr(target, 'behavior', None) is record['behavior']):
                event = 'idle'
                _emit(state, eid, target, event)
            after = _observe(target)
            mode = sync.motion.get(eid, {}).get('_r27_mode')
            results.append(_record(state, eid, target, event,
                                   reason or 'cleared', before, after, False, mode))
        except Exception as error:
            _failure(state, eid, error)
            if first_error is None:
                first_error = error
    # A released actor cannot leave the other eight actors' ownership uncleared.
    if first_error is not None:
        raise first_error
    return results


def status(sync, entity=None):
    """Actual native graph evidence and actor-specific audit, plus sync totals."""
    state = _store(sync)
    if entity is None:
        entity = sync.entities.get(sync.remote['id'])
    entry = _entry(sync, entity)
    eid = entry['id'] if entry is not None else None
    observed = _observe(entity) if entity is not None else None
    record = state['entities'].get(eid)
    if record is not None and (record['entity'] is not entity
            or record['behavior'] is not getattr(entity, 'behavior', None)):
        record = None
    audit = state['audits'].get(eid) or {}
    last = audit.get('last')
    if last is not None and (entity is None or last['native_id'] != entity.id):
        last = None
    return {'entity_id': eid, 'scope': 'guest-lineup-heroes',
            'available': observed is not None,
            'running': observed['running'] if observed is not None else False,
            'observed': observed,
            # Flat aliases let the compact AI observer retain the same native
            # evidence without retaining the entire nested audit per frame.
            'node': observed['node'] if observed is not None else None,
            'cur_anim': observed['cur_anim'] if observed is not None else None,
            'curr_anim': observed['curr_anim'] if observed is not None else None,
            'reason': last.get('reason') if last is not None else None,
            'mode': sync.motion.get(eid, {}).get('_r27_mode'),
            'requested_running': bool(record and record['desired']),
            'owned_run': bool(record and record['owned_run']),
            'sent': audit.get('sent', 0), 'errors': audit.get('errors', 0),
            'idle_retries': audit.get('idle_retries', 0),
            'idle_retry_exhaustions': audit.get('idle_retry_exhaustions', 0),
            'idle_retry_exhausted': bool(record and record['idle_retry_exhausted']),
            'idle_retry_after': record['idle_retry_after'] if record else None,
            'last_error': audit.get('last_error'), 'last': last,
            'total_sent': state['sent'], 'total_errors': state['errors'],
            'total_last_error': state['last_error']}


def status_all(sync):
    return dict((row['id'], status(sync, sync.entities[row['id']]))
                for row in (getattr(sync, 'config', None) or {}).get('lineup', ())
                if _candidate(sync, sync.entities.get(row['id'])))

