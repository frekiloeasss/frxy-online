"""Host-authoritative input/state transport. Native adapter supplies the simulation.

This module never calculates damage or marks an unbound game as playable.
"""
import copy
import math
import threading
import time
import json

ENTITY_LIMIT = 65535


EVENT_BATCH_BYTES = 524288


def reliable_event_prefix(events, count):
    """Byte-bounded contiguous prefetch; receipt never acknowledges replay."""
    result = []
    size = 2
    for event in events[:count]:
        event_size = len(json.dumps(event, separators=(',', ':')).encode('utf8'))
        addition = event_size + (1 if result else 0)
        if size + addition > EVENT_BATCH_BYTES:
            break
        result.append(event)
        size += addition
    return result


def tree(value, depth=0):
    """Bounded data, never code or method names to invoke."""
    # Native maps encode as {$map: [[key, value], ...]}, three JSON levels
    # for one native level. The adapter caps native nesting at 24.
    if depth > 80:
        raise SyncError('data nesting limit')
    if value is None or type(value) is bool:
        return value
    if type(value) in (int, float):
        return number(value, 2**53-1)
    if isinstance(value, str):
        if len(value) > 4096:
            raise SyncError('string limit')
        return value
    if isinstance(value, list) and len(value) <= 2048:
        return [tree(v, depth+1) for v in value]
    if isinstance(value, dict) and len(value) <= 256:
        if any(not isinstance(k, str) or len(k) > 128 for k in value):
            raise SyncError('invalid data key')
        return {k: tree(v, depth+1) for k, v in value.items()}
    raise SyncError('unsupported data')


def battle_event(value):
    if not isinstance(value, dict):
        raise SyncError('invalid event')
    kind = value.get('kind')
    if kind not in ('spawn', 'despawn', 'skill', 'volume', 'death', 'revive', 'outcome',
                    'state_add', 'state_remove', 'state_consume', 'state_refresh', 'state_seed'):
        raise SyncError('unsupported event')
    result = {'seq': integer(value.get('seq'), 1, 2**53-1), 'kind': kind,
              'actor': integer(value.get('actor', 0), 0, ENTITY_LIMIT),
              'data': tree(value.get('data'))}
    if len(json.dumps(result)) > 65536:
        raise SyncError('event size limit')
    if kind == 'outcome':
        if not isinstance(result['data'], dict) or type(result['data'].get('winner')) is not int or result['data']['winner'] not in (1, 2):
            raise SyncError('invalid battle outcome')
    return result


class SyncError(ValueError):
    pass


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise SyncError('invalid integer')
    return value


def number(value, limit=10000000):
    if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > limit:
        raise SyncError('invalid number')
    return value


def vector(value, limit):
    if not isinstance(value, list) or len(value) != 3:
        raise SyncError('invalid vector')
    return [number(v, limit) for v in value]


def input_command(value):
    if not isinstance(value, dict):
        raise SyncError('invalid command')
    result = {'seq': integer(value.get('seq'), 1, 2**53-1), 'kind': value.get('kind')}
    if result['kind'] == 'move':
        result['direction'] = vector(value.get('direction'), 1)
        if sum(v*v for v in result['direction']) > 1.001:
            raise SyncError('direction must be normalized')
    elif result['kind'] == 'skill':
        result['slot'] = integer(value.get('slot'), -1, 255)
        result['skill'] = integer(value.get('skill'), 1, 1000000)
        result['target'] = integer(value.get('target', 0), 0, ENTITY_LIMIT)
        result['aim'] = vector(value.get('aim', [0, 0, 0]), 100000)
        result['vector'] = vector(value.get('vector', [0, 0, 0]), 100000)
    elif result['kind'] == 'upgrade':
        result['slot'] = integer(value.get('slot'), 0, 255)
    elif result['kind'] == 'buy':
        result['item'] = integer(value.get('item'), 1, 10000000)
    elif result['kind'] == 'awaken':
        result['key'] = integer(value.get('key'), 1, 10000000)
    elif result['kind'] == 'surrender':
        # Only intent crosses the wire. Camp, winner and results are calculated
        # by the host from the authenticated participant's entity.
        if set(value) != {'seq', 'kind'}:
            raise SyncError('invalid surrender command')
    else:
        raise SyncError('unsupported command')
    return result


def presentation_header(value, event_seq):
    if not isinstance(value, dict) or set(value) != {'version', 'barrier'}:
        raise SyncError('invalid presentation header')
    version = integer(value.get('version'), 1, 3)
    barrier = integer(value.get('barrier'), 0, integer(event_seq, 0, 2**53-1))
    return {'version': version, 'barrier': barrier}


def presentation_entity(value, header, event_seq):
    keys = {'mode', 'continuous', 'epoch', 'barrier'} if header['version'] >= 2 else {'mode', 'continuous', 'epoch'}
    npc = header['version'] == 3 and isinstance(value, dict) and 'kind' in value
    if npc:
        keys |= {'kind', 'spawn_seq', 'seed_seq', 'generation'}
    if (not isinstance(value, dict) or set(value) != keys
            or value.get('mode') not in ('walk', 'idle', 'blocked')
            or type(value.get('continuous')) is not bool):
        raise SyncError('invalid human presentation metadata')
    result = {'mode': value['mode'], 'continuous': value['continuous'],
              'epoch': integer(value.get('epoch'), 0, 2**53-1)}
    if header['version'] >= 2:
        result['barrier'] = integer(value.get('barrier'), header['barrier'], event_seq)
    if npc:
        if value['kind'] != 'Monster':
            raise SyncError('invalid NPC presentation kind')
        result['kind'] = value['kind']
        result['spawn_seq'] = integer(value['spawn_seq'], 1, event_seq)
        result['seed_seq'] = integer(value['seed_seq'], result['spawn_seq']+1, event_seq)
        result['generation'] = integer(value['generation'], result['spawn_seq'], event_seq)
    return result


def npc_registry_events(registry, events, match):
    """Derive dynamic identities only from the reliable host event stream."""
    result = {eid: dict(row) for eid, row in registry.items()}
    heroes = {row['id'] for row in match['lineup']}
    for event in events:
        eid, kind, seq, data = event['actor'], event['kind'], event['seq'], event['data']
        if eid in heroes:
            continue
        if kind == 'spawn':
            result.pop(eid, None)
            try:
                if not isinstance(data, dict) or data.get('kind') != 'Monster':
                    continue
                content = data['content']
                if not isinstance(content, dict) or set(content) != {'$map'}:
                    continue
                pairs = content['$map']
                if not isinstance(pairs, list) or any(not isinstance(p, list) or len(p) != 2 for p in pairs):
                    continue
                fields = dict(pairs)
                if len(fields) != len(pairs):
                    continue
                hero = integer(fields.get('hero_id'), 1, 1000000)
                camp = integer(fields.get('camp'), 0, 8)
                npc_type = integer(fields.get('type'), 1, 15)
                if any(fields.get(key) not in (None, '', 0) for key in ('host_id', 'owner_id', 'summon_id')):
                    continue
                result[eid] = dict(kind='Monster', hero_id=hero, camp=camp, type=npc_type,
                    spawn_seq=seq, seed_seq=0, generation=seq, alive=True, retired=False)
            except (KeyError, TypeError, ValueError):
                continue
        elif eid in result:
            row = result[eid]
            if kind == 'state_seed' and not row['seed_seq'] and not row.get('retired', False):
                row['seed_seq'] = seq
            elif kind == 'death':
                row['alive'], row['generation'] = False, seq
            elif kind == 'revive' and not row.get('retired', False):
                row['alive'], row['generation'] = True, seq
            elif kind == 'despawn':
                row['alive'], row['retired'], row['generation'] = False, True, seq
    return result


def npc_snapshot_asof(frame, registry, match):
    # A request can append a newer lifecycle than its captured snapshot. Drop
    # only known NPC rows older than that reliable lifecycle; never roll them
    # forward or reject the otherwise valid request because its identity ended.
    if not frame or frame.get('presentation', {}).get('version') != 3:
        return frame
    heroes = {row['id'] for row in match['lineup']}
    entities = [data for data in frame['entities'] if data['id'] in heroes
        or frame.get('event_seq', 0) >= registry.get(data['id'], {}).get('generation', 0)]
    if len(entities) == len(frame['entities']):
        return frame
    result = dict(frame)
    result['entities'] = entities
    return result


def presentation_members(frame, match, registry=None):
    if 'presentation' not in frame:
        return
    heroes = {row['id']: row for row in match['lineup']}
    for data in frame['entities']:
        if 'presentation' in data:
            hero = heroes.get(data['id'])
            value = data['presentation']
            if hero:
                if ('kind' in value or not hero.get('hero_id')
                        or (hero['hero_id'], hero['camp']) != (data['hero_id'], data['camp'])):
                    raise SyncError('presentation lineup hero identity mismatch')
            else:
                npc = (registry or {}).get(data['id'])
                if (frame['presentation']['version'] != 3 or not npc or not npc['alive']
                        or not npc['seed_seq'] or 'kind' not in value
                        or (npc['hero_id'], npc['camp']) != (data['hero_id'], data['camp'])
                        or any(value[key] != npc[key] for key in ('kind', 'spawn_seq', 'seed_seq', 'generation'))):
                    raise SyncError('unconfirmed NPC presentation identity')


def snapshot(value):
    if not isinstance(value, dict):
        raise SyncError('invalid snapshot')
    result = {'tick': integer(value.get('tick'), 1, 2**53-1),
              'game_time': number(value.get('game_time')),
              'entities': []}
    if 'event_seq' in value:
        result['event_seq'] = integer(value['event_seq'], 0, 2**53-1)
    if 'presentation' in value:
        result['presentation'] = presentation_header(value['presentation'], result.get('event_seq'))
    entities = value.get('entities')
    if not isinstance(entities, list) or len(entities) > 512:
        raise SyncError('invalid entity count')
    seen = set()
    for entity in entities:
        if not isinstance(entity, dict):
            raise SyncError('invalid entity')
        eid = integer(entity.get('id'), 1, ENTITY_LIMIT)
        if eid in seen:
            raise SyncError('duplicate entity')
        seen.add(eid)
        data = {'id': eid, 'hero_id': integer(entity.get('hero_id', 0), 0, 1000000),
                'camp': integer(entity.get('camp'), 0, 8),
                'position': vector(entity.get('position'), 100000),
                'yaw': number(entity.get('yaw'), 1000)}
        if 'presentation' in entity:
            if 'presentation' not in result:
                raise SyncError('presentation entity without frame header')
            data['presentation'] = presentation_entity(entity['presentation'], result['presentation'], result['event_seq'])
        for field in ('hp', 'mp', 'gold', 'total_gold', 'level'):
            if field in entity:
                data[field] = number(entity[field])
        if 'mhp' in entity:
            data['mhp'] = number(entity['mhp'])
            if data['mhp'] <= 0:
                raise SyncError('invalid maximum HP')
        if 'properties' in entity:
            data['properties'] = tree(entity['properties'])
            if len(json.dumps(data['properties'])) > 8192:
                raise SyncError('entity properties size limit')
        if 'combat_states' in entity:
            data['combat_states'] = tree(entity['combat_states'])
            if len(json.dumps(data['combat_states'])) > 16384:
                raise SyncError('combat states size limit')
        if 'skills' in entity:
            skills = entity['skills']
            if not isinstance(skills, dict) or len(skills) > 32:
                raise SyncError('invalid skill levels')
            data['skills'] = {}
            for button, level in skills.items():
                if not isinstance(button, str) or not button.isdecimal() or len(button) > 3 or int(button) > 255:
                    raise SyncError('invalid skill button')
                data['skills'][button] = integer(level, 0, 100)
        for field in ('equipment', 'awakens'):
            if field in entity:
                values = entity[field]
                if not isinstance(values, list) or len(values) > 32:
                    raise SyncError('invalid loadout')
                data[field] = [integer(v, 0, 10000000) for v in values]
        result['entities'].append(data)
    if len(json.dumps(result)) > 524288:
        raise SyncError('snapshot size limit')
    return result


class BattleSync:
    def __init__(self, rooms, clock=time.monotonic):
        self.rooms = rooms
        self.clock = clock
        self.lock = threading.RLock()
        self.matches = {}

    def exchange(self, uid, body):
        # Lock order is always rooms -> transport; leave cannot race a commit.
        with self.rooms.lock, self.lock:
            room = self.rooms.state(uid)
            match = room.get('match')
            if not match or body.get('match_id') != match['id']:
                raise SyncError('unknown or stale match')
            if room['phase'] not in ('loading', 'awaiting_adapter'):
                raise SyncError('room not loading')
            now = self.clock()
            live = {r['match']['id'] for r in self.rooms.rooms.values() if r.get('match')}
            for mid in list(self.matches):
                if mid not in live:
                    del self.matches[mid]
            state = self.matches.get(match['id'])
            if state is None:
                state = {'peers': {}, 'input_seq': 0, 'acked': 0,
                         'commands': [], 'snapshot': None, 'created': now, 'aborted': False,
                         'event_received': 0, 'event_acked': 0, 'events': [], 'outcome': None}
            host = uid == room['host']
            # Optional guest capability: omit state the game thread has already
            # applied. Absence preserves full-snapshot replies to older clients.
            event_window = 16
            if 'event_window' in body:
                if host:
                    raise SyncError('only guest can request event prefetch')
                event_window = integer(body['event_window'], 16, 64)
                if event_window not in (16, 64):
                    raise SyncError('unsupported event prefetch window')
            snapshot_tick = None
            if 'snapshot_tick' in body:
                snapshot_tick = integer(body['snapshot_tick'], 0, 2**53-1)
            commands = body.get('commands', [])
            if not isinstance(commands, list) or len(commands) > 32:
                raise SyncError('too many commands')
            if host and commands:
                raise SyncError('host must simulate its own input')
            if not host and ('snapshot' in body or 'ack_input' in body):
                raise SyncError('only host can publish state or acknowledge input')
            if not host and 'events' in body:
                raise SyncError('only host can publish battle events')
            if host and 'ack_event' in body:
                raise SyncError('only guest can acknowledge battle events')
            events = body.get('events', [])
            if not isinstance(events, list) or len(events) > 64:
                raise SyncError('too many events')
            event_expected = state['event_received'] + 1
            event_additions = []
            verdict = state['outcome']
            for event in map(battle_event, events):
                if event['seq'] < event_expected:
                    continue
                if event['seq'] != event_expected:
                    raise SyncError('event sequence gap')
                if verdict is not None:
                    raise SyncError('battle already ended')
                if event['kind'] == 'outcome':
                    verdict = event
                event_additions.append(event)
                event_expected += 1
            event_ack = integer(body.get('ack_event', state['event_acked']), state['event_acked'], state['event_received'])
            if len(state['events']) + len(event_additions) > 1024:
                raise SyncError('event queue full')
            validated = [input_command(c) for c in commands]
            # Retries may repeat an already accepted prefix; unseen commands are contiguous.
            expected = state['input_seq'] + 1
            additions = []
            for command in validated:
                if command['seq'] < expected:
                    continue
                if command['seq'] != expected:
                    raise SyncError('input sequence gap')
                additions.append(command)
                expected += 1
            if len(state['commands']) + len(additions) > 256:
                raise SyncError('input queue full')
            ack = integer(body.get('ack_input', state['acked']), 0, state['input_seq'])
            if ack < state['acked']:
                raise SyncError('stale input acknowledgement')
            npc_registry = npc_registry_events(state.get('npc_registry', {}), event_additions, match)
            frame = snapshot(body['snapshot']) if 'snapshot' in body else None
            frame = npc_snapshot_asof(frame, npc_registry, match)
            if frame:
                presentation_members(frame, match, npc_registry)
            if frame and state['snapshot'] and frame['tick'] < state['snapshot']['tick']:
                raise SyncError('stale snapshot')
            # Readiness is specific to the prototype capability, not full 5V5 simulation.
            bound = body.get('bound', False)
            if type(bound) is not bool:
                raise SyncError('invalid readiness')
            # Older clients bootstrap the initial manifest but have no loading
            # skill menu. They can acknowledge revision 1; after a newer client
            # changes it, both must explicitly apply the updated manifest.
            loadout_revision = integer(body.get('loadout_revision', 1), 1, match.get('loadout_revision', 1))
            if bound and body.get('adapter') not in ('hero-sync-v1', 'world-sync-v1'):
                raise SyncError('unsupported native adapter')
            finished = state['outcome'] is not None and state['event_acked'] >= state['outcome']['seq']
            if not finished and now - state['created'] > 60 and len(state['peers']) < 2:
                state['aborted'] = True
            # Keep the authoritative queues for a bounded reconnect window.
            # A live client must still report fresh state before play resumes.
            if not finished and any(now-p['seen'] > 60 for p in state['peers'].values()):
                state['aborted'] = True
            self.matches[match['id']] = state
            if not state['aborted']:
                state['peers'][uid] = {'seen': now, 'bound': bound, 'adapter': body.get('adapter'),
                                      'loadout_revision': loadout_revision}
                state['commands'].extend(additions)
                state['input_seq'] = expected - 1
                state['acked'] = ack
                state['commands'] = [c for c in state['commands'] if c['seq'] > ack]
                if frame:
                    state['snapshot'] = frame
                state['npc_registry'] = npc_registry
                state['events'].extend(event_additions)
                state['event_received'] = event_expected - 1
                state['event_acked'] = event_ack
                state['events'] = [e for e in state['events'] if e['seq'] > event_ack]
                state['outcome'] = verdict
            finished = state['outcome'] is not None and state['event_acked'] >= state['outcome']['seq']
            ready = (not state['aborted'] and len(state['peers']) == 2 and
                     all(p['bound'] and now-p['seen'] <= 2 for p in state['peers'].values()) and
                     (not match.get('loadout_sync', False) or
                      all(p.get('loadout_revision', 1) == match.get('loadout_revision', 1) for p in state['peers'].values())) and
                     len({p['adapter'] for p in state['peers'].values()}) == 1)
            if ready and not match.get('loadout_locked', False):
                # exchange holds rooms.lock for validation and commit, so a
                # concurrent skill edit either wins before this or is rejected.
                live_room = self.rooms.rooms[room['code']]
                live_room['match']['loadout_locked'] = True
                live_room['revision'] += 1
                match['loadout_locked'] = True
            frame = state['snapshot'] if not host else None
            if frame and snapshot_tick is not None and frame['tick'] <= snapshot_tick:
                frame = None
            response = {'match_id': match['id'], 'host': room['host'],
                        'loadout_revision': match.get('loadout_revision', 1),
                        'loadout_locked': match.get('loadout_locked', False),
                        'loadout_sync': match.get('loadout_sync', False),
                        'control_sync_connected': ready,
                        'status': 'aborted' if state['aborted'] else ('completed' if finished else ('active' if ready else 'paused')),
                        'received_input': state['input_seq'], 'acked_input': state['acked'],
                        'commands': state['commands'] if host else [],
                        'snapshot': frame,
                        'events': [] if host else reliable_event_prefix(state['events'], event_window),
                        'received_event': state['event_received'], 'acked_event': state['event_acked'],
                        'outcome': state['outcome'],
                        'battle_connected': False}
            if match.get('loadout_sync', False):
                response['lineup'] = match['lineup']
            return copy.deepcopy(response)
