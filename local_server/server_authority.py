"""Server-owned simulation boundary. No player can publish authoritative state.

A real EngineRuntime factory is mandatory. This module does not implement NeoX
physics/skills and must not be advertised as a complete battle runtime.
"""
import copy
import threading
import time
import logging
from battle_sync import input_command, snapshot, battle_event, reliable_event_prefix, SyncError

ADAPTER = 'server-authority-v1'

class RuntimeUnavailable(RuntimeError):
    pass

class ServerAuthority:
    def __init__(self, rooms, runtime_factory=None, clock=time.monotonic, hz=30):
        if type(hz) is not int or not 10 <= hz <= 60:
            raise ValueError('invalid simulation frequency')
        self.rooms, self.factory, self.clock, self.hz = rooms, runtime_factory, clock, hz
        self.sessions = {}
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self.thread = None

    def start(self):
        with self.lock:
            if self.thread is not None:
                raise RuntimeError('simulation scheduler already started')
            if self.factory is None:
                raise RuntimeUnavailable('SERVER_RUNTIME_UNAVAILABLE')
            self.thread = threading.Thread(target=self._run, daemon=True, name='frxy-server-authority')
            self.thread.start()

    def _run(self):
        interval = 1.0 / self.hz
        while not self.stop.wait(interval):
            self.advance()

    def close(self):
        self.stop.set()
        if self.thread is not None:
            self.thread.join(3)
        with self.lock:
            for session in self.sessions.values():
                self._close_runtime(session)

    @staticmethod
    def _close_runtime(session):
        if not session['closed']:
            session['closed'] = True
            session['runtime'].close()

    def _session(self, match):
        if match['id'] in self.sessions:
            return self.sessions[match['id']]
        if self.factory is None:
            raise RuntimeUnavailable('SERVER_RUNTIME_UNAVAILABLE')
        if len(self.sessions)>=256:
            for key,value in list(self.sessions.items()):
                if value['closed']:
                    del self.sessions[key]
        if len(self.sessions)>=256:
            raise RuntimeUnavailable('SERVER_RUNTIME_CAPACITY')
        # The factory is installed by the server operator, never provided by a
        # player request, module name, executable path or uploaded code.
        runtime = self.factory(copy.deepcopy(match))
        try:
            if runtime.authority != ADAPTER:
                raise RuntimeUnavailable('SERVER_RUNTIME_AUTHORITY_MISMATCH')
            roster = {p['hero_id'] for p in match['lineup']}
            if not roster <= set(runtime.supported_heroes):
                raise RuntimeUnavailable('SERVER_RUNTIME_ROSTER_UNSUPPORTED')
        except Exception:
            runtime.close()
            raise
        now = self.clock()
        players = {p['user_id']:p['id'] for p in match['humans']}
        session = dict(runtime=runtime,closed=False,created=now,last_step=now,
            players=players,peers={},pending=[],sequence=0,events=[],event_seq=0,
            snapshot=None,error=None,outcome=None,completed=False,
            received={uid:0 for uid in players},acked={uid:0 for uid in players},
            event_acks={uid:0 for uid in players})
        self.sessions[match['id']] = session
        return session

    def _active(self, session, now):
        return (not session['error'] and not session['closed'] and
            session['runtime'].ready and
            set(session['peers']) == set(session['players']) and
            all(p['bound'] and now-p['seen'] <= 2 and p.get('loadout_revision',1)==session.get('loadout_revision',1)
                for p in session['peers'].values()))

    def exchange(self, uid, body):
        if not isinstance(body, dict) or set(body) - {'match_id','adapter','bound','commands','ack_event','snapshot_tick','loadout_revision','event_window'}:
            raise SyncError('players may submit input only')
        if body.get('adapter') != ADAPTER or type(body.get('bound')) is not bool:
            raise SyncError('server authority adapter required')
        commands = body.get('commands', [])
        if not isinstance(commands,list) or len(commands)>64:
            raise SyncError('input batch limit')
        validated = [input_command(command) for command in commands]
        window=body.get('event_window',16)
        if type(window) is not int or window not in (16,64):
            raise SyncError('invalid event window')
        cursor = body.get('snapshot_tick',0)
        if type(cursor) is not int or cursor<0:
            raise SyncError('invalid snapshot cursor')
        # Match membership is authenticated at the existing account endpoint.
        # Keep the rooms -> simulation lock order consistent with room actions.
        with self.rooms.lock, self.lock:
            room = self.rooms._get(uid)
            match = room.get('match')
            if not match or body.get('match_id') != match['id']:
                raise SyncError('invalid match')
            session = self._session(match)
            if uid not in session['players']:
                raise SyncError('not a human participant')
            revision = body.get('loadout_revision',1)
            if type(revision) is not int or not 1 <= revision <= match.get('loadout_revision',1):
                raise SyncError('loadout revision mismatch')
            ack = body.get('ack_event',session['event_acks'][uid])
            if type(ack) is not int or not session['event_acks'][uid] <= ack <= session['event_seq']:
                raise SyncError('invalid event acknowledgement')
            expected = session['received'][uid]+1
            additions = []
            for command in validated:
                if command['seq'] < expected:
                    continue
                if command['seq'] != expected:
                    raise SyncError('input sequence gap')
                additions.append(command)
                expected += 1
            if len(session['pending'])+len(additions)>256:
                raise SyncError('input queue limit')
            if session['outcome'] and additions:
                raise SyncError('battle completed')
            now = self.clock()
            session['loadout_revision']=match.get('loadout_revision',1)
            configure=getattr(session['runtime'],'configure_match',None)
            if configure:
                configure(match)
            session['peers'][uid] = dict(seen=now,bound=body['bound'],loadout_revision=revision)
            session['event_acks'][uid] = ack
            if not session['error']:
                for command in additions:
                    session['sequence'] += 1
                    session['pending'].append(dict(order=session['sequence'],user_id=uid,
                        actor=session['players'][uid],command=command))
                session['received'][uid] = expected-1
            minimum_ack = min(session['event_acks'].values())
            session['events'] = [event for event in session['events'] if event['seq']>minimum_ack]
            if session['outcome'] and minimum_ack>=session['outcome']['seq']:
                session['completed'] = True
                self._close_runtime(session)
            active = self._active(session,now)
            frame = session['snapshot']
            return copy.deepcopy(dict(match_id=match['id'],authority=ADAPTER,host=room['host'],
                status='aborted' if session['error'] else ('completed' if session['completed'] else ('active' if active else 'paused')),
                control_sync_connected=active,acked_input=session['acked'][uid],
                received_event=session['event_seq'],acked_event=session['event_acks'][uid],
                received_input=session['received'][uid],events=reliable_event_prefix([event for event in session['events'] if event['seq']>ack],window),
                snapshot=frame if frame and frame['tick']>cursor else None,
                outcome=session['outcome'],error=session['error'],commands=[],
                loadout_revision=match.get('loadout_revision',1),
                loadout_locked=match.get('loadout_locked',False),
                loadout_sync=match.get('loadout_sync',False),lineup=match['lineup'],
                battle_connected=False,
                server_tick=frame['tick'] if frame else 0))

    def advance(self):
        """Called by the server scheduler, independently of player HTTP polls."""
        with self.rooms.lock, self.lock:
            now = self.clock()
            for match_id, session in list(self.sessions.items()):
                if session['closed']:
                    continue
                members = session['players']
                rooms = [self.rooms.membership.get(uid) for uid in members]
                room = self.rooms.rooms.get(rooms[0]) if rooms and len(set(rooms))==1 else None
                if not room or (room.get('match') or {}).get('id') != match_id:
                    session['error'] = 'MATCH_CLOSED'
                elif getattr(session['runtime'],'failure',None):
                    session['error'] = 'SERVER_RUNTIME_FAILED'
                elif not session['outcome'] and (now-session['created']>60 and
                        (set(session['peers'])!=set(members) or any(now-p['seen']>60 for p in session['peers'].values()))):
                    session['error'] = 'RECONNECT_TIMEOUT'
                if session['error']:
                    self._close_runtime(session)
                    continue
                active=self._active(session,now) and not session['outcome']
                set_active=getattr(session['runtime'],'set_active',None)
                if set_active:
                    set_active(bool(active))
                if not active:
                    session['last_step'] = now
                    continue
                # Never catch up an unbounded wall-time gap after a pause.
                if now-session['last_step'] < 1.0/self.hz:
                    continue
                try:
                    batch = copy.deepcopy(session['pending'])
                    result = session['runtime'].step(1.0/self.hz,batch)
                    if result is None:
                        session['last_step']=now
                        continue
                    frame = snapshot(result['snapshot'])
                    events = [battle_event(value) for value in result.get('events',[])]
                    explicit_acks=result.get('acked_inputs')
                    acknowledgements=dict(session['acked'])
                    if explicit_acks is None:
                        for envelope in batch:
                            acknowledgements[envelope['user_id']]=envelope['command']['seq']
                    else:
                        if not isinstance(explicit_acks,dict) or set(explicit_acks)-set(members):
                            raise SyncError('invalid runtime acknowledgement map')
                        for uid,ack in explicit_acks.items():
                            if type(ack) is not int or not session['acked'][uid]<=ack<=session['received'][uid]:
                                raise SyncError('invalid runtime input acknowledgement')
                            acknowledgements[uid]=ack
                    progressed=acknowledgements!=session['acked'] or bool(events)
                    if session['snapshot'] and (frame['tick']<session['snapshot']['tick'] or
                            (frame['tick']==session['snapshot']['tick'] and not progressed)):
                        raise SyncError('server tick did not advance')
                    expected = session['event_seq']+1
                    for event in events:
                        if event['seq']!=expected:
                            raise SyncError('server event sequence gap')
                        expected+=1
                    if len(events)+len(session['events'])>1024:
                        raise SyncError('reliable event backlog limit')
                    for event in events:
                        if session['outcome']:
                            raise SyncError('event after outcome')
                        if event['kind']=='outcome':
                            session['outcome']=event
                    session['snapshot']=frame
                    session['events'].extend(events)
                    session['event_seq']=expected-1
                    session['acked']=acknowledgements
                    session['pending']=[envelope for envelope in session['pending']
                        if envelope['command']['seq']>acknowledgements[envelope['user_id']]]
                    session['last_step']=now
                    room['match']['loadout_locked']=True
                except Exception:
                    # Do not accept player state as a replacement for a failed
                    # trusted simulation. Diagnostic detail remains server-side.
                    session['error']='SERVER_SIMULATION_FAILED'
                    logging.getLogger(__name__).exception('Trusted simulation failed for match %s',match_id)
                    self._close_runtime(session)
