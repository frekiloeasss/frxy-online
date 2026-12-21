# coding: utf-8
"""R29 bounded hero/NPC presentation with reliable dynamic identity proofs."""
import math

VERSION = 3
MAX_NORMAL_SPEED = 120.0
MAX_CONTINUOUS_GAP = .25
MODES = frozenset(('walk', 'idle', 'blocked'))
SAFE_NPC_KINDS = frozenset(('Monster', 'MonsterHome'))
NPC_TYPES = frozenset(range(1, 16))
STATE_EVENTS = frozenset(('state_add', 'state_remove', 'state_consume', 'state_refresh', 'state_seed'))
CANCEL_EVENTS = frozenset(('skill', 'spawn', 'despawn', 'death', 'revive', 'outcome'))

try:
    INTEGERS = (int, long)
except NameError:
    INTEGERS = (int,)


def _integer(value):
    return isinstance(value, INTEGERS) and not isinstance(value, bool) and 0 <= value <= 2**53-1


def _number(value, bound=100000.):
    return (isinstance(value, INTEGERS + (float,)) and not isinstance(value, bool)
            and not math.isnan(value) and not math.isinf(value) and abs(value) <= bound)


def _point(value):
    return isinstance(value, (list, tuple)) and len(value) == 3 and all(_number(x) for x in value)


def _distance(left, right):
    return math.sqrt(sum((a-b)**2 for a,b in zip(left, right)))


def normal_mode(entity):
    """Only native states observed in this build qualify for early presentation."""
    if (getattr(entity, 'isDead', False) or getattr(entity, 'is_pool_prepare', False)
            or getattr(entity, 'IsSummon', False)
            or getattr(entity, 'transport_status', False)
            or getattr(entity, 'transport_status_locked', False)):
        return 'blocked'
    state = type(getattr(entity, 'curr_state', None)).__name__
    if type(entity).__name__ == 'Monster' and getattr(entity, 'IsHero', None) in (False, 0):
        if (getattr(entity, 'type', None) not in NPC_TYPES
                or getattr(entity, 'born_anim_timer', None) or getattr(entity, 'beh_timer', None)
                or any(getattr(entity, key, None) not in (None, '', 0) for key in ('host_id', 'owner_id', 'summon_id'))):
            return 'blocked'
        return 'walk' if state == 'MoveState' else 'idle' if state == 'IdleState' else 'blocked'
    if not getattr(entity, 'IsHero', False):
        return 'blocked'
    moving = bool(getattr(entity, 'is_moving', False))
    if state == 'MoveState' and moving:
        return 'walk'
    if state == 'IdleState' and not moving:
        return 'idle'
    return 'blocked'


def strict_mode(entity):
    mode = normal_mode(entity)
    try:
        movable = getattr(entity, 'is_movable', None)
        if mode not in ('walk', 'idle') or not callable(movable):
            return 'blocked'
        allowed = movable()
        if not (allowed is True or (type(allowed) in INTEGERS and allowed == 1)):
            return 'blocked'
    except Exception:
        return 'blocked'
    return mode


def _entries(sync):
    return dict((row['id'], row) for row in sync.config['lineup'])


def _remote_ids(sync):
    heroes = tuple(eid for eid in _entries(sync) if eid != sync.me['id'])
    return heroes + tuple(eid for eid in sync._r29_npc_bindings if npc_binding(sync, eid) is not None)

def _is_remote_id(sync, eid, object_counts=None):
    # Match membership in _remote_ids without revalidating unrelated NPCs.
    # No identity cache: npc_binding rechecks the native object/lifecycle now.
    if eid in _entries(sync):
        return eid != sync.me['id']
    return npc_binding(sync, eid, object_counts=object_counts) is not None


def _object_counts(sync):
    counts = {}
    for entity in sync.entities.values():
        key = id(entity)
        counts[key] = counts.get(key, 0) + 1
    return counts


def _unique_object(sync, eid, entity, object_counts):
    if object_counts is not None:
        return object_counts.get(id(entity), 0) == 1
    return not any(other_id != eid and other is entity
                   for other_id, other in sync.entities.items())


def _reset(sync):
    sync._r27_presentation_barrier = 0
    sync._r28_presentation_global = 0
    sync._r28_presentation_barriers = {}
    sync._r28_presentation_full_hp = {}
    sync._r28_presentation_version = 1
    sync._r29_npc_bindings = {}
    sync._r29_npc_full_generations = {}
    sync._r29_npc_lifecycles = {}
    sync._r29_host_received_seq = 0
    sync._r29_npc_hooked_classes = set()
    sync._r28_reconcile_checkpoint = None
    sync._r28_reconcile_once = {}
    sync._r28_reconcile_active = set()
    if not hasattr(sync, '_r28_reconcile_audit'):
        sync._r28_reconcile_audit = dict(recovered=0, removed=0, errors=0,
            stack_decrements=0, skipped=0, skipped_stale=0, events=[])
    sync._r27_presentation_history = {}
    sync._r27_presentation_epochs = {}
    sync._r27_presentation_transport = set()
    sync._r27_presentation_full_epochs = {}
    sync._r27_presentation_full_entities = {}
    sync._r27_presentation_visual_ticks = {}
    sync._r27_presentation_requires_full = {}


def _invalidate_guest_baseline(sync):
    sync._r27_presentation_full_epochs.clear()
    sync._r27_presentation_full_entities.clear()
    sync._r27_presentation_visual_ticks.clear()
    sync._r28_presentation_full_hp.clear()
    sync._r29_npc_full_generations.clear()


def _npc_birth(data):
    if not isinstance(data, dict) or data.get('kind') != 'Monster':
        return None
    try:
        content = data['content']
        if not isinstance(content, dict) or set(content) != set(('$map',)):
            return None
        pairs = content['$map']
        if not isinstance(pairs, list) or any(not isinstance(pair, list) or len(pair) != 2 for pair in pairs):
            return None
        fields = dict(pairs)
        if len(fields) != len(pairs):
            return None
        hero, camp, kind = fields.get('hero_id'), fields.get('camp'), fields.get('type')
        if (not _integer(hero) or not 0 < hero <= 1000000
                or not _integer(camp) or camp > 8 or not _integer(kind) or kind not in NPC_TYPES
                or any(fields.get(key) not in (None, '', 0) for key in ('host_id', 'owner_id', 'summon_id'))):
            return None
        return dict(kind='Monster', hero_id=hero, camp=camp, type=kind)
    except (KeyError, TypeError, ValueError):
        return None


def _npc_object(sync, eid, binding, object_counts=None):
    entity = sync.entities.get(eid)
    if (eid in _entries(sync) or entity is None or entity is not binding.get('entity')
            or binding.get('invalidated', False) or binding.get('native_id') is None
            or getattr(entity, 'id', None) != binding['native_id']
            or type(entity).__name__ != 'Monster' or getattr(entity, 'IsHero', None) not in (False, 0)
            or getattr(entity, 'IsSummon', False) or not _integer(getattr(entity, 'type', None))
            or getattr(entity, 'type', None) not in NPC_TYPES
            or getattr(entity, 'space', None) is not sync.space
            or not _unique_object(sync, eid, entity, object_counts)
            or any(getattr(entity, key, None) not in (None, '', 0) for key in ('host_id', 'owner_id', 'summon_id'))
            or (getattr(entity, 'hero_id', None), getattr(entity, 'camp', None), getattr(entity, 'type', None))
                != (binding['hero_id'], binding['camp'], binding['type'])):
        return None
    return entity


def npc_binding(sync, eid, entity=None, object_counts=None):
    binding = sync._r29_npc_bindings.get(eid)
    if not binding or not binding['alive'] or not binding['seed_seq']:
        return None
    native = _npc_object(sync, eid, binding, object_counts)
    if (native is None or (entity is not None and entity is not native)
            or getattr(native, 'isDead', False) or getattr(native, 'is_pool_prepare', False)):
        return None
    confirmed = sync._r29_host_received_seq if sync.host else sync.event_ack
    if max(binding['spawn_seq'], binding['seed_seq'], binding['generation']) > confirmed:
        return None
    return binding


def _forget_npc_full(sync, eid):
    for values in (sync._r27_presentation_full_epochs, sync._r27_presentation_full_entities,
                   sync._r27_presentation_visual_ticks, sync._r28_presentation_full_hp,
                   sync._r29_npc_full_generations):
        values.pop(eid, None)


def _record_npc_event(sync, kind, eid, data, seq):
    if eid in _entries(sync):
        return
    if kind == 'spawn':
        _forget_npc_full(sync, eid)
        sync._r29_npc_bindings.pop(eid, None)
        birth = _npc_birth(data)
        if birth is not None:
            birth.update(entity=sync.entities.get(eid), spawn_seq=seq, seed_seq=0,
                generation=seq, alive=True, invalidated=False,
                native_id=getattr(sync.entities.get(eid), 'id', None))
            if _npc_object(sync, eid, birth) is not None:
                sync._r29_npc_bindings[eid] = birth
                sync._r29_npc_lifecycles[eid] = seq
        return
    binding = sync._r29_npc_bindings.get(eid)
    if binding is None:
        return
    if kind == 'state_seed' and not binding['seed_seq']:
        binding['seed_seq'] = seq
    elif kind in ('death', 'revive'):
        sync._r29_npc_lifecycles[eid] = seq
        binding['alive'], binding['generation'] = kind == 'revive', seq
        _forget_npc_full(sync, eid)
        _cancel_remote(sync, eid)
    elif kind == 'despawn':
        sync._r29_npc_lifecycles[eid] = seq
        _forget_npc_full(sync, eid)
        sync._r29_npc_bindings.pop(eid, None)
        _cancel_remote(sync, eid)


def _npc_spawn_type(sync, kind, eid, data):
    # Original register's fallback dictionary can omit type. Emit the settled
    # native type in the reliable birth record, never infer it from hero IDs.
    entity = sync.entities.get(eid)
    if (kind != 'spawn' or not isinstance(data, dict) or data.get('kind') != 'Monster'
            or type(entity).__name__ != 'Monster' or getattr(entity, 'type', None) not in NPC_TYPES):
        return data
    content = data.get('content')
    if (not isinstance(content, dict) or set(content) != set(('$map',)) or not isinstance(content['$map'], list)
            or any(not isinstance(pair, list) or len(pair) != 2 for pair in content['$map'])):
        return data
    result = dict(data)
    result['content'] = {'$map': [list(pair) for pair in content['$map'] if pair[0] != 'type']
                         + [['type', entity.type]]}
    return result


def _independent_npc(sync, eid):
    entity = sync.entities.get(eid)
    return bool(entity is not None and type(entity).__name__ in SAFE_NPC_KINDS
        and getattr(entity, 'IsHero', None) in (False, 0)
        and not getattr(entity, 'IsSummon', False)
        and not getattr(entity, 'isDead', False) and not getattr(entity, 'is_pool_prepare', False)
        and all(getattr(entity, name, None) in (None, '', 0) for name in ('host_id', 'owner_id', 'summon_id')))


def _event_dependencies(sync, kind, actor, data):
    """Return exact hero dependencies, or None for a global/opaque dependency.

    This classifies presentation only. Native replay and ACK remain unchanged.
    NPC effects on a hero still emit that hero's states/lifecycle; HP, native
    movable state and latched transport/HSM epochs are independently checked.
    """
    entries = _entries(sync)
    if kind == 'outcome' or kind not in STATE_EVENTS | CANCEL_EVENTS | frozenset(('volume',)):
        return None
    # Attack volumes can have area/delayed targets outside encoded references.
    if kind == 'volume':
        return None
    refs, count = set(), [0]
    def scan(value, depth=0):
        count[0] += 1
        if depth > 80 or count[0] > 8192:
            raise ValueError('opaque dependency tree')
        if value is None or isinstance(value, bool):
            return
        if isinstance(value, INTEGERS + (float,)):
            if not _number(value, 2**53-1):
                raise ValueError('invalid dependency number')
            return
        try:
            strings = (str, unicode)
        except NameError:
            strings = (str,)
        if isinstance(value, strings):
            return
        if isinstance(value, (list, tuple)):
            for child in value:
                scan(child, depth+1)
            return
        if not isinstance(value, dict):
            raise ValueError('opaque dependency value')
        tags = [key for key in value if isinstance(key, strings) and key.startswith('$')]
        if tags:
            if len(value) != 1 or len(tags) != 1:
                raise ValueError('ambiguous dependency tag')
            tag = tags[0]
            if tag in ('$entity', '$avatar'):
                eid = value[tag]
                if not _integer(eid) or eid <= 0:
                    raise ValueError('invalid dependency identity')
                if eid in entries:
                    refs.add(eid)
                elif tag == '$avatar' or not _independent_npc(sync, eid):
                    raise ValueError('unbound dependency identity')
                elif eid in sync._r29_npc_bindings:
                    refs.add(eid)
                return
            if tag == '$space':
                raise ValueError('global space dependency')
            if tag not in ('$map', '$tuple', '$vector', '$matrix', '$data_function', '$formula_path'):
                raise ValueError('unknown dependency tag')
            if not isinstance(value[tag], list):
                raise ValueError('invalid dependency container')
            if tag == '$map' and any(not isinstance(pair, list) or len(pair) != 2 for pair in value[tag]):
                raise ValueError('invalid dependency map')
            if tag == '$vector' and not _point(value[tag]):
                raise ValueError('invalid dependency vector')
            if tag == '$matrix' and (len(value[tag]) != 4 or any(
                    not isinstance(row, list) or len(row) != 4 or not all(_number(x) for x in row)
                    for row in value[tag])):
                raise ValueError('invalid dependency matrix')
            if tag in ('$data_function', '$formula_path') and (len(value[tag]) != 2
                    or not isinstance(value[tag][0], strings)
                    or not value[tag][0].startswith(('common_data.', 'client_data.'))
                    or (tag == '$data_function' and not isinstance(value[tag][1], strings))):
                raise ValueError('invalid dependency formula')
        for key, child in value.items():
            if not isinstance(key, strings):
                raise ValueError('invalid dependency key')
            scan(child, depth+1)
    try:
        scan(data)
    except Exception:
        return None
    if kind == 'skill' and (not isinstance(data, dict) or set(data) != set(('skill', 'target', 'extra'))
            or not _integer(data['skill']) or data['skill'] <= 0):
        return None
    if kind in STATE_EVENTS - frozenset(('state_seed',)) and (not isinstance(data, dict)
            or set(data) != set(('args', 'kwargs'))
            or not isinstance(data['args'], (list, dict)) or not isinstance(data['kwargs'], dict)):
        return None
    if actor in entries:
        refs.add(actor)
        return refs
    if not _independent_npc(sync, actor):
        return None
    if actor in sync._r29_npc_bindings:
        refs.add(actor)
    return refs


def _safe_npc_event(sync, kind, actor):
    # Only independent wave creation/removal and its initial state seed are
    # presentation-independent. Ordinary state/skill/lifecycle events remain
    # barriers, even when they target another unit.
    if actor in _entries(sync) or kind not in ('spawn', 'despawn', 'state_seed'):
        return False
    entity = sync.entities.get(actor)
    if (entity is None or type(entity).__name__ not in SAFE_NPC_KINDS
            or getattr(entity, 'IsHero', None) not in (False, 0)
            or getattr(entity, 'IsSummon', False)):
        return False
    for name in ('host_id', 'owner_id', 'summon_id'):
        if getattr(entity, name, None) not in (None, '', 0):
            return False
    if kind == 'state_seed' and actor in sync.seeded_states:
        return False
    return True


def metadata(frame):
    """Validate on the engine side too: direct peer snapshots bypass HTTP schema."""
    header = frame.get('presentation')
    entities = frame.get('entities', ())
    if 'presentation' not in frame:
        if any('presentation' in data for data in entities):
            raise ValueError('presentation entity without frame header')
        return None
    if (not isinstance(header, dict) or set(header) != set(('version', 'barrier'))
            or not _integer(header['version']) or header['version'] not in (1, 2, VERSION)
            or not _integer(header['barrier']) or not _integer(frame.get('event_seq'))
            or header['barrier'] > frame['event_seq']):
        raise ValueError('invalid presentation header')
    for data in entities:
        value = data.get('presentation')
        if 'presentation' not in data:
            continue
        keys = ('mode', 'continuous', 'epoch', 'barrier') if header['version'] >= 2 else ('mode', 'continuous', 'epoch')
        npc = header['version'] == 3 and isinstance(value, dict) and 'kind' in value
        if npc:
            keys += ('kind', 'spawn_seq', 'seed_seq', 'generation')
        if (not isinstance(value, dict) or set(value) != set(keys)
                or value['mode'] not in ('walk', 'idle', 'blocked') or type(value['continuous']) is not bool
                or not _integer(value['epoch'])):
            raise ValueError('invalid human presentation metadata')
        if header['version'] >= 2 and (not _integer(value['barrier'])
                or not header['barrier'] <= value['barrier'] <= frame['event_seq']):
            raise ValueError('invalid hero presentation barrier')
        if npc and (value['kind'] != 'Monster'
                or not all(_integer(value[key]) and 0 < value[key] <= frame['event_seq']
                           for key in ('spawn_seq', 'seed_seq', 'generation'))
                or value['seed_seq'] <= value['spawn_seq'] or value['generation'] < value['spawn_seq']):
            raise ValueError('invalid NPC presentation identity')
    return header


def _identity(sync, data, object_counts=None):
    entry = _entries(sync).get(data.get('id'))
    if entry is None:
        binding = npc_binding(sync, data.get('id'), object_counts=object_counts)
        value = data.get('presentation') or {}
        if (binding is None or (data.get('hero_id'), data.get('camp')) != (binding['hero_id'], binding['camp'])
                or any(value.get(key) != binding[key] for key in ('kind', 'spawn_seq', 'seed_seq', 'generation'))):
            return None
        return binding['entity']
    if 'kind' in (data.get('presentation') or {}):
        return None
    entity = sync.entities.get(data['id'])
    if (entity is None or not getattr(entity, 'IsHero', False)
            or getattr(entity, 'IsSummon', False) or getattr(entity, 'space', None) is not sync.space
            or not _unique_object(sync, data['id'], entity, object_counts)
            or (data.get('hero_id'), data.get('camp')) != (entry['hero_id'], entry['camp'])
            or (getattr(entity, 'hero_id', None), getattr(entity, 'camp', None)) != (entry['hero_id'], entry['camp'])):
        return None
    return entity


def _requires_full_blocks(sync, eid, version, frame_seq):
    seq = sync._r27_presentation_requires_full.get(eid)
    if seq is None:
        return False
    # Keep the marker until reliable full-state application for auditing. V2's
    # separate epoch/entity/HP/native-state guards can permit position-only
    # presentation after this exact dependency has actually replayed and ACKed.
    # V1 still needs the original complete snapshot confirmation.
    return not (version >= 2 and _integer(seq) and _integer(frame_seq)
                and seq <= sync.event_ack and seq <= frame_seq)


def _full_apply(sync, frame, original):
    previous = sync._r28_reconcile_checkpoint
    sync._r28_reconcile_checkpoint = ((frame['tick'], frame['event_seq'])
        if not sync.host and frame and _integer(frame.get('event_seq'))
        and frame['event_seq'] == sync.event_ack else None)
    try:
        return original(sync, frame)
    finally:
        sync._r28_reconcile_checkpoint = previous


def _debuff_audit(entity):
    def scalar(value):
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        return value if value is None or isinstance(value, (bool,) + INTEGERS + (float,)) else None
    try:
        debuff = getattr(entity, 'debuff', None)
        counts = getattr(debuff, 'status_count', {})
        return dict(bits=scalar(getattr(debuff, 'bits', None)),
            const_bits=scalar(getattr(debuff, '_const_bits', None)),
            feature_bits=scalar(getattr(debuff, 'feature_bits', None)),
            count2=scalar(counts.get(2)) if isinstance(counts, dict) else None)
    except Exception as error:
        return dict(unavailable=type(error).__name__)


def _remove_reconciled_state(sync, entity, cache, state):
    """Undo only native need_recover effects, then preserve forced deletion."""
    audit = sync._r28_reconcile_audit
    stno, level, attacker, target = state.st_no, state.st_lvl, state.atk_id, state.tgt_id
    key = id(state)
    current = cache.get_state_instance(stno, attacker, target)
    if (current is not state or getattr(state, 'deleted', False)
            or stno in cache.pre_remove_cache or key in sync._r28_reconcile_active):
        audit['skipped'] += 1
        return
    owner = getattr(cache, 'owner', None)
    if (owner is None or getattr(owner, '_is_destroyed', False)
            or not getattr(owner, 'space', None)
            or not cache.has_state(stno, level, attacker, target)):
        audit['skipped'] += 1
        return
    # Verified native ACCUMULATE_RULE_5 == 5: forced removal first decrements
    # state_count and returns without deleting while more than one stack exists.
    if state.get_data('accumulate_rule', 0) == 5 and state.state_count > 1:
        cache.remove_state(stno, level, atk_id=attacker, tgt_id=target, force=True)
        audit['stack_decrements'] += 1
        return
    checkpoint = sync._r28_reconcile_checkpoint
    row = dict(tick=checkpoint[0], seq=checkpoint[1], ack=sync.event_ack,
        eid=next((eid for eid, value in sync.entities.items() if value is entity), None),
        stno=stno, lv=level, recover_only=True, before=_debuff_audit(entity),
        recovered=False, removed=False)
    sync._r28_reconcile_active.add(key)
    try:
        if sync._r28_reconcile_once.get(key) is not state:
            # Native remove(force<0) uses precisely these eight arguments.
            # Borrow its pre_remove_cache guard only around recovery, so direct
            # native callbacks cannot recursively remove the same state.
            sync._r28_reconcile_once[key] = state
            cache.pre_remove_cache.add(stno)
            try:
                cache.activate_state_trigger(cache.STAGE_REMOVE_STATE,
                    stno, attacker, target, 1, 1, 1, True)
            finally:
                cache.pre_remove_cache.remove(stno)
            audit['recovered'] += 1
            row['recovered'] = True
        # Recovery handlers can replace state instances. Never delete a newer
        # instance with the same state number/source/target from a stale list.
        if (cache.get_state_instance(stno, attacker, target) is state
                and stno not in cache.pre_remove_cache):
            cache.remove_state(stno, level, atk_id=attacker, tgt_id=target, force=True)
        if cache.get_state_instance(stno, attacker, target) is not state:
            sync._r28_reconcile_once.pop(key, None)
            audit['removed'] += 1
            row['removed'] = True
    except Exception as error:
        audit['errors'] += 1
        row['error'] = type(error).__name__
        raise
    finally:
        sync._r28_reconcile_active.discard(key)
        row['after'] = _debuff_audit(entity)
        if len(audit['events']) < 128:
            audit['events'].append(row)


def _decorate(sync, frame):
    result = dict(frame)
    result['presentation'] = dict(version=VERSION, barrier=sync._r28_presentation_global)
    result['entities'] = list(frame['entities'])
    clock = frame.get('game_time')
    for index, data in enumerate(frame['entities']):
        is_hero = data['id'] in _entries(sync)
        binding = None if is_hero else npc_binding(sync, data['id'])
        if not is_hero and binding is None:
            continue
        eid = data['id']
        entity = _identity(sync, data) if is_hero else binding['entity']
        mode = strict_mode(entity) if entity is not None else 'blocked'
        point = data['position']
        previous = sync._r27_presentation_history.get(eid)
        epoch = sync._r27_presentation_epochs.get(eid, 0)
        continuous = False
        if previous is not None:
            dt = clock-previous['clock'] if _number(clock) and _number(previous['clock']) else -1
            distance = _distance(point, previous['point'])
            normal = mode in ('walk', 'idle') and previous['mode'] in ('walk', 'idle')
            continuous = bool(normal and previous['entity'] is entity
                and eid not in sync._r27_presentation_transport
                and ((dt == 0 and distance < .000001)
                     or (0 < dt <= MAX_CONTINUOUS_GAP and distance <= 1.+MAX_NORMAL_SPEED*dt)))
            if not continuous and (mode != previous['mode'] or distance > .000001
                                   or previous['entity'] is not entity
                                   or eid in sync._r27_presentation_transport or dt < 0 or dt > MAX_CONTINUOUS_GAP):
                epoch += 1
        sync._r27_presentation_epochs[eid] = epoch
        sync._r27_presentation_history[eid] = dict(clock=clock, point=tuple(point), mode=mode, entity=entity)
        sync._r27_presentation_transport.discard(eid)
        value = dict(data)
        value['presentation'] = dict(mode=mode, continuous=continuous, epoch=epoch,
            barrier=max(sync._r28_presentation_global, sync._r28_presentation_barriers.get(eid, 0)))
        if binding is not None:
            value['presentation'].update((key, binding[key]) for key in ('kind', 'spawn_seq', 'seed_seq', 'generation'))
            value['presentation']['barrier'] = max(value['presentation']['barrier'],
                binding['seed_seq'], binding['generation'])
        result['entities'][index] = value
    sync.last_frame = result
    return result


def early_positions(sync, frame):
    return _early_positions_validated(sync, frame, metadata(frame))


def _early_positions_validated(sync, frame, header):
    # Call only immediately after metadata(frame), without a native callback.
    if not sync.host and not sync.connected:
        _invalidate_guest_baseline(sync)
    if (header is None or sync.host or not sync.running or not sync.bound or not sync.connected
            or sync.error or sync.outcome or header['barrier'] > sync.event_ack):
        return
    tick = frame.get('tick')
    if not _integer(tick) or tick <= 0:
        raise ValueError('invalid presentation tick')
    for data in frame['entities']:
        value = data.get('presentation')
        eid = data.get('id')
        if value is None or eid == sync.me['id']:
            continue
        v2 = header['version'] >= 2
        # Reject already shown, blocked or unconfirmed targets using only wire
        # fields and local proof dictionaries before any native identity scan.
        if (not value['continuous'] or value['mode'] not in ('walk', 'idle')
                or (v2 and value['barrier'] > sync.event_ack)
                or sync._r27_presentation_full_epochs.get(eid) != value['epoch']
                or _requires_full_blocks(sync, eid, header['version'], frame.get('event_seq'))
                or tick <= max(sync.last_tick, sync._r27_presentation_visual_ticks.get(eid, 0))
                or (v2 and data.get('hp') != sync._r28_presentation_full_hp.get(eid))
                or not _number(data.get('hp')) or data['hp'] <= 0
                or not _point(data.get('position')) or not _number(data.get('yaw'), 1000.)):
            continue
        # Every actual display still proves current native identity/life/state.
        entity = _identity(sync, data)
        if (entity is None or sync._r27_presentation_full_entities.get(eid) is not entity
                or getattr(entity, 'isDead', False) or getattr(entity, 'is_pool_prepare', False)
                or normal_mode(entity) not in ('walk', 'idle')
                or (eid not in _entries(sync) and sync._r29_npc_full_generations.get(eid) != value['generation'])
                or not _number(getattr(entity, 'hp', None)) or entity.hp <= 0
                or not getattr(entity, '_model_ready', False)):
            continue
        if v2 and (strict_mode(entity) == 'blocked'
                or data['hp'] != sync._r28_presentation_full_hp.get(eid)
                or entity.hp != sync._r28_presentation_full_hp.get(eid)):
            continue
        # This is a display update only. It never changes full last_tick,
        # event_ack, equipment, combat properties or the guest game clock.
        value_data = dict(data)
        value_data['_r27_presentation_tick'] = tick
        value_data['_r27_motion_mode'] = value['mode']
        if eid not in _entries(sync):
            value_data['_r29_npc_generation'] = value['generation']
        sync.receive_position(entity, value_data)
        sync._r27_presentation_visual_ticks[eid] = tick



def _cached_early_candidate(sync, frame):
    """Pure-field prefilter only; any display still validates schema/native."""
    header = frame.get('presentation')
    if header is None:
        return False
    if not isinstance(header, dict):
        return True  # Let the strict validator report malformed cached metadata.
    version, barrier = header.get('version'), header.get('barrier')
    if (not _integer(version) or version not in (1, 2, VERSION)
            or not _integer(barrier) or not _integer(frame.get('event_seq'))
            or barrier > frame['event_seq']):
        return True
    if barrier > sync.event_ack:
        return False
    tick = frame['tick']
    for data in frame.get('entities', ()):
        value = data.get('presentation')
        if value is None:
            if 'presentation' in data:
                return True
            continue
        if not isinstance(value, dict):
            return True
        eid = data.get('id')
        if eid == sync.me['id']:
            continue
        if value.get('continuous') is False or value.get('mode') == 'blocked':
            continue
        if value.get('continuous') is not True or value.get('mode') not in ('walk', 'idle'):
            return True
        if version >= 2:
            if not _integer(value.get('barrier')):
                return True
            if value['barrier'] > sync.event_ack:
                continue
        if (tick <= sync._r27_presentation_visual_ticks.get(eid, 0)
                or sync._r27_presentation_full_epochs.get(eid) != value.get('epoch')
                or _requires_full_blocks(sync, eid, version, frame.get('event_seq'))
                or (version >= 2 and data.get('hp') != sync._r28_presentation_full_hp.get(eid))):
            continue
        return True
    return False


def _cancel_remote(sync, eid):
    try:
        import local_teammate_motion
        local_teammate_motion.cancel(sync, forget=True, eid=eid)
    except ImportError:
        sync.motion.pop(eid, None)


def _suspend(sync, event):
    if sync.host:
        return
    actor, kind = event['actor'], event['kind']
    if sync._r28_presentation_version >= 2:
        if kind in ('spawn', 'despawn') and actor not in _entries(sync):
            # Creation identity is unavailable before native replay. The host's
            # header already guards unproven creation; never require a full
            # frame merely to prove a non-lineup actor does not own hero motion.
            targets = ()
        else:
            dependencies = _event_dependencies(sync, kind, actor, event.get('data'))
            targets = _remote_ids(sync) if dependencies is None else tuple(eid for eid in dependencies if _is_remote_id(sync, eid))
    elif kind in ('skill', 'volume', 'outcome'):
        targets = _remote_ids(sync)
    elif _is_remote_id(sync, actor):
        targets = (actor,)
    else:
        targets = ()
    for eid in targets:
        sync._r27_presentation_requires_full[eid] = event['seq']
        if actor != eid or kind not in CANCEL_EVENTS:
            # State replay and other units' effects block new targets until full.
            # Let the existing bounded segment finish at its old authority
            # target without restarting its walk graph for normal state edits.
            continue
        _cancel_remote(sync, eid)


def enable():
    import local_world_sync as world
    cls = world.WorldSync
    if getattr(cls, '_r27_presentation_enabled', False):
        return
    original_init = cls.__init__
    def initialize(sync, config):
        original_init(sync, config)
        _reset(sync)
    cls.__init__ = initialize

    original_bind = cls.bind
    def bind(sync):
        result = original_bind(sync)
        if result and sync.host:
            for entity_cls in set(type(sync.entities[eid]) for eid in _entries(sync)):
                def make(original):
                    def transport(entity, *args, **kwargs):
                        if sync.running and getattr(entity, 'space', None) is sync.space:
                            for eid in _entries(sync):
                                if sync.entities.get(eid) is entity:
                                    sync._r27_presentation_transport.add(eid)
                        return original(entity, *args, **kwargs)
                    return transport
                for method in ('transport', 'start_action', 'stop_action'):
                    sync.hook(entity_cls, method, make)
                def state_hook(original):
                    def set_state(entity, *args, **kwargs):
                        before = type(getattr(entity, 'curr_state', None)).__name__
                        result = original(entity, *args, **kwargs)
                        after = type(getattr(entity, 'curr_state', None)).__name__
                        if (sync.running and getattr(entity, 'space', None) is sync.space
                                and (before not in ('IdleState', 'MoveState') or after not in ('IdleState', 'MoveState'))):
                            for eid in _entries(sync):
                                if sync.entities.get(eid) is entity:
                                    sync._r27_presentation_transport.add(eid)
                        return result
                    return set_state
                sync.hook(entity_cls, 'set_state', state_hook)
        return result
    cls.bind = bind

    original_prepare = cls.prepare_entity
    def prepare_entity(sync, entity):
        result = original_prepare(sync, entity)
        entity_cls = type(entity)
        if entity_cls.__name__ != 'Monster' or entity_cls in sync._r29_npc_hooked_classes:
            return result
        sync._r29_npc_hooked_classes.add(entity_cls)
        if sync.host:
            def discontinuity(original):
                def changed(native, *args, **kwargs):
                    for eid, binding in list(sync._r29_npc_bindings.items()):
                        if binding['entity'] is native and getattr(native, 'space', None) is sync.space:
                            sync._r27_presentation_transport.add(eid)
                    return original(native, *args, **kwargs)
                return changed
            for name in ('transport', 'start_action', 'stop_action'):
                sync.hook(entity_cls, name, discontinuity)
            def state_change(original):
                def changed(native, *args, **kwargs):
                    before = type(getattr(native, 'curr_state', None)).__name__
                    result = original(native, *args, **kwargs)
                    after = type(getattr(native, 'curr_state', None)).__name__
                    if before not in ('IdleState', 'MoveState') or after not in ('IdleState', 'MoveState'):
                        for eid, binding in list(sync._r29_npc_bindings.items()):
                            if binding['entity'] is native:
                                sync._r27_presentation_transport.add(eid)
                    return result
                return changed
            sync.hook(entity_cls, 'set_state', state_change)
        def pool_change(original):
            def initialize(native, *args, **kwargs):
                for eid, binding in list(sync._r29_npc_bindings.items()):
                    if binding['entity'] is not native or getattr(native, 'space', None) is not sync.space:
                        continue
                    _forget_npc_full(sync, eid)
                    _cancel_remote(sync, eid)
                    if sync.host and sync.running:
                        # Retire network identity before native reuse. The
                        # original read/register waits for settled caller data
                        # and allocates a new reliable spawn/seed identity.
                        sync.emit('despawn', eid, None)
                        sync.retired_ids[eid] = native.id
                        sync.retired_by_native[native.id] = eid
                        sync.ids.pop(native.id, None)
                        sync.entities.pop(eid, None)
                    else:
                        binding['alive'] = False
                        binding['invalidated'] = True
                return original(native, *args, **kwargs)
            return initialize
        sync.hook(entity_cls, 'pool_init_from_dict', pool_change)
        return result
    cls.prepare_entity = prepare_entity

    original_emit = cls.emit
    def emit(sync, kind, actor, data):
        if sync.host:
            data = _npc_spawn_type(sync, kind, actor, data)
        independent = _safe_npc_event(sync, kind, actor) if sync.host else False
        dependencies = _event_dependencies(sync, kind, actor, data) if sync.host else None
        before = sync.event_seq
        result = original_emit(sync, kind, actor, data)
        if sync.host and sync.event_seq > before:
            _record_npc_event(sync, kind, actor, data, sync.event_seq)
        if sync.host and sync.event_seq > before and not independent:
            sync._r27_presentation_barrier = sync.event_seq
            if dependencies is None:
                sync._r28_presentation_global = sync.event_seq
            else:
                for eid in dependencies:
                    sync._r28_presentation_barriers[eid] = sync.event_seq
        return result
    cls.emit = emit

    original_read = cls.read_snapshot
    def read_snapshot(sync):
        frame = original_read(sync)
        return _decorate(sync, frame) if sync.host and not sync.outcome else frame
    cls.read_snapshot = read_snapshot

    original_response = cls.apply
    def response(sync, payload):
        result = original_response(sync, payload)
        if sync.host and _integer(payload.get('received_event')):
            if payload['received_event'] > sync.event_seq:
                raise ValueError('server receipt exceeds published event sequence')
            sync._r29_host_received_seq = max(sync._r29_host_received_seq, payload['received_event'])
        return result
    cls.apply = response

    original_merge = cls.merge_guest_response
    def merge(sync, response):
        if not sync.host and not sync.connected:
            _invalidate_guest_baseline(sync)
        if response.get('snapshot') is not None:
            header = metadata(response['snapshot'])
            sync._r28_presentation_version = header['version'] if header else 1
        result = original_merge(sync, response)
        if response.get('snapshot') is not None:
            early_positions(sync, response['snapshot'])
        return result
    cls.merge_guest_response = merge

    original_receive = cls.receive_position
    own_receive = 'receive_position' in cls.__dict__
    def receive(sync, entity, data):
        if (_is_remote_id(sync, data['id'])
                and data['id'] in getattr(sync, '_r27_skip_position_ids', ())):
            return
        if own_receive:
            return original_receive(sync, entity, data)
        return super(cls, sync).receive_position(entity, data)
    cls.receive_position = receive

    original_apply = cls.apply_guest_snapshot
    def apply_snapshot(sync, frame):
        if not sync.host and frame and _integer(frame.get('event_seq')):
            entities = [data for data in frame['entities'] if data['id'] in _entries(sync)
                or frame['event_seq'] >= sync._r29_npc_lifecycles.get(data['id'], 0)]
            if len(entities) != len(frame['entities']):
                frame = dict(frame)
                frame['entities'] = entities
        if not frame or frame['tick'] <= sync.last_tick:
            return _full_apply(sync, frame, original_apply)
        header = metadata(frame)
        if header is None:
            _invalidate_guest_baseline(sync)
            return _full_apply(sync, frame, original_apply)
        sync._r28_presentation_version = header['version']
        # Keep the original reliable-event and entity-existence gates.
        if frame.get('event_seq', 0) > sync.event_ack or any(data['id'] not in sync.entities for data in frame['entities']):
            return _full_apply(sync, frame, original_apply)
        copy_frame = dict(frame)
        copy_frame['entities'] = list(frame['entities'])
        skip = set()
        blocked_rows = {}
        # This preparation phase only reads identity and builds dictionaries.
        # No proof/index survives original_apply or any native receive callback.
        prepared_objects = _object_counts(sync)
        for index, data in enumerate(frame['entities']):
            value = data.get('presentation')
            npc_entity = None
            if value is not None and 'kind' in value:
                npc_entity = _identity(sync, data, prepared_objects)
                if npc_entity is None:
                    raise ValueError('unconfirmed NPC presentation identity')
            if value is None and data['id'] not in _entries(sync):
                binding = sync._r29_npc_bindings.get(data['id'])
                if (binding is not None and _npc_object(sync, data['id'], binding, prepared_objects) is not None
                        and frame.get('event_seq', 0) >= binding['generation']
                        and sync.event_ack >= binding['generation']):
                    decorated = dict(data)
                    decorated.update(_r29_npc_full_snap=True,
                        _r29_npc_generation=binding['generation'],
                        _r27_force_snap=True, _r27_motion_mode='blocked')
                    copy_frame['entities'][index] = decorated
            if value is None or (npc_entity is None and not _is_remote_id(sync, data['id'], prepared_objects)):
                continue
            eid = data['id']
            # Reuse only this row's proof before any native/full callback. The
            # receive wrapper and post-full confirmation still validate fresh.
            if npc_entity is None and _identity(sync, data, prepared_objects) is None:
                raise ValueError('presentation lineup hero identity mismatch')
            epoch = sync._r27_presentation_full_epochs.get(eid)
            if epoch is not None and value['epoch'] < epoch:
                raise ValueError('presentation epoch regressed')
            changed_epoch = (epoch != value['epoch']
                or sync._r27_presentation_full_entities.get(eid) is not sync.entities[eid]
                or (eid not in _entries(sync) and sync._r29_npc_full_generations.get(eid) != value['generation']))
            if not changed_epoch and sync._r27_presentation_visual_ticks.get(eid, 0) >= frame['tick']:
                skip.add(eid)
            decorated = dict(data)
            decorated['_r27_motion_mode'] = value['mode']
            if eid not in _entries(sync):
                decorated['_r29_npc_generation'] = value['generation']
                if sync._r29_npc_full_generations.get(eid) != value['generation']:
                    decorated['_r27_force_snap'] = True
                if value['mode'] == 'blocked':
                    decorated['_r29_npc_full_snap'] = True
                    decorated['_r29_npc_blocked_full_snap'] = True
                    blocked_rows[eid] = decorated
            if changed_epoch or not value['continuous'] or value['mode'] == 'blocked':
                decorated['_r27_force_snap'] = True
            copy_frame['entities'][index] = decorated
        previous_skip = getattr(sync, '_r27_skip_position_ids', None)
        sync._r27_skip_position_ids = skip
        previous_blocked = getattr(sync, '_r29_npc_blocked_full_context', None)
        sync._r29_npc_blocked_full_context = (frame['tick'], frame['event_seq'], blocked_rows,
            sync.last_tick, sync.event_ack)
        try:
            result = _full_apply(sync, copy_frame, original_apply)
        finally:
            if previous_skip is None:
                delattr(sync, '_r27_skip_position_ids')
            else:
                sync._r27_skip_position_ids = previous_skip
            if previous_blocked is None:
                delattr(sync, '_r29_npc_blocked_full_context')
            else:
                sync._r29_npc_blocked_full_context = previous_blocked
        if sync.last_tick == frame['tick']:
            # Native replay/property/receive callbacks may have changed objects.
            # Rebuild after full application; never reuse preparation indexes.
            confirmed_objects = _object_counts(sync)
            for data in frame['entities']:
                value = data.get('presentation')
                if value is None and _is_remote_id(sync, data['id'], confirmed_objects):
                    eid = data['id']
                    sync._r27_presentation_full_epochs.pop(eid, None)
                    sync._r27_presentation_full_entities.pop(eid, None)
                    sync._r28_presentation_full_hp.pop(eid, None)
                    sync._r29_npc_full_generations.pop(eid, None)
                if value is not None and _is_remote_id(sync, data['id'], confirmed_objects):
                    eid = data['id']
                    sync._r27_presentation_full_epochs[eid] = value['epoch']
                    sync._r27_presentation_full_entities[eid] = sync.entities[eid]
                    if header['version'] >= 2 and _number(data.get('hp')):
                        sync._r28_presentation_full_hp[eid] = data['hp']
                    else:
                        sync._r28_presentation_full_hp.pop(eid, None)
                    if eid not in _entries(sync):
                        sync._r29_npc_full_generations[eid] = value['generation']
                    sync._r27_presentation_visual_ticks[eid] = max(frame['tick'], sync._r27_presentation_visual_ticks.get(eid, 0))
                    if frame.get('event_seq', 0) >= sync._r27_presentation_requires_full.get(eid, 0):
                        sync._r27_presentation_requires_full.pop(eid, None)
        return result
    cls.apply_guest_snapshot = apply_snapshot

    original_reconcile = cls.reconcile_states
    def reconcile_states(sync, entity, states):
        if sync.host:
            return original_reconcile(sync, entity, states)
        checkpoint = sync._r28_reconcile_checkpoint
        if checkpoint is None or checkpoint[1] != sync.event_ack:
            sync._r28_reconcile_audit['skipped_stale'] += 1
            return
        desired = dict(((state[0], state[4], state[5]), state) for state in states)
        cache = entity.state_cache
        current = dict(((state.st_no, state.atk_id, state.tgt_id), state)
            for state in list(cache.combat_states.values()))
        for key, state in current.items():
            if key not in desired or desired[key][1] != state.st_lvl:
                _remove_reconciled_state(sync, entity, cache, state)
        missing = [state for key, state in desired.items()
            if key not in current or current[key].st_lvl != state[1]]
        if missing:
            entity.apply_buffs(missing)
    cls.reconcile_states = reconcile_states

    original_event = cls.apply_event
    def apply_event(sync, event):
        _suspend(sync, event)
        result = original_event(sync, event)
        if result and not sync.host:
            _record_npc_event(sync, event['kind'], event['actor'], event['data'], event['seq'])
        if (result and not sync.host and _is_remote_id(sync, event['actor'])
                and event['kind'] in STATE_EVENTS
                and normal_mode(sync.entities.get(event['actor'])) == 'blocked'):
            # A completed state replay may have entered control/death/transport.
            # Retain normal locomotion segments, but never run one through a
            # newly blocked native state. Reliable ACK remains the caller's job.
            _cancel_remote(sync, event['actor'])
        return result
    cls.apply_event = apply_event

    original_tick = cls.tick_guest_events
    def retry_cached(sync, token):
        # The frame may arrive before its presentation barrier is replayed.
        # Re-check that cached frame on the game thread when ACK advances;
        # waiting for another network response would retain the spawn hitch.
        if token is not sync.guest_event_token or not sync.guest_events_valid():
            return
        frame = sync.guest_snapshot
        if not frame or frame.get('tick', 0) <= sync.last_tick:
            return
        if _cached_early_candidate(sync, frame):
            _early_positions_validated(sync, frame, metadata(frame))
    def tick_guest_events(sync, token):
        try:
            retry_cached(sync, token)
            before = (sync.event_ack, sync.last_tick)
            result = original_tick(sync, token)
            # Native replay that succeeds advances ACK; full submission advances
            # last_tick. A blocked model check invokes no native gameplay. The
            # next native frame's pre-retry still observes asynchronous changes.
            if result and (sync.event_ack, sync.last_tick) != before:
                retry_cached(sync, token)
            return result
        except Exception as error:
            sync.cancel_guest_events(clear=True)
            sync.fail(type(error).__name__ + ': ' + str(error))
            return False
    cls.tick_guest_events = tick_guest_events

    original_halt = cls.halt_remote
    def halt(sync, *args, **kwargs):
        if not sync.host and not sync.connected:
            # The network-timeout pump may have no response/snapshot to merge.
            _invalidate_guest_baseline(sync)
        return original_halt(sync, *args, **kwargs)
    cls.halt_remote = halt

    for name in ('stop', 'fail'):
        original = getattr(cls, name)
        def make(original):
            def ended(sync, *args, **kwargs):
                try:
                    return original(sync, *args, **kwargs)
                finally:
                    _reset(sync)
            return ended
        setattr(cls, name, make(original))
    cls._r27_presentation_enabled = True
