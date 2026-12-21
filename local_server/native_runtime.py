"""Asynchronous trusted NeoX worker -> ServerAuthority runtime adapter.

This module owns routing and acknowledgement state, not game rules. The game
rules execute in a dedicated server-controlled original NeoX process.
"""
import copy
import hmac
import secrets
import threading
import time
from battle_sync import snapshot,battle_event,integer,SyncError
from server_authority import ADAPTER,RuntimeUnavailable

class WorkerAuthenticationError(ValueError):
    pass

class NativeRuntime:
    authority=ADAPTER
    def __init__(self,match,supported_heroes,start_worker,stop_worker,clock=time.monotonic):
        self.match=copy.deepcopy(match)
        self.supported_heroes=frozenset(supported_heroes)
        self.clock=clock
        self.token=secrets.token_urlsafe(32)
        self.lock=threading.RLock()
        self.closed=False
        self.failure=None
        self.created=clock()
        self.last_seen=None
        self.bound=False
        self.worker_revision=0
        self.play_enabled=False
        self.loadout_locked=False
        self.frame=None
        self.events=[]
        self.received_event=0
        self.delivered_tick=0
        self.queued_order=0
        self.applied_order=0
        self.commands=[]
        self.source_commands={}
        self.input_acks={p['user_id']:0 for p in match['humans']}
        self.outcome=None
        self._stop_worker=stop_worker
        def launch():
            try:
                start_worker(self)
            except Exception:
                import logging
                logging.getLogger(__name__).exception('Dedicated native worker startup failed for %s',match['id'])
                with self.lock:
                    self.failure='WORKER_START_FAILED'
        self.launch_thread=threading.Thread(target=launch,daemon=True,name='frxy-native-start')
        self.launch_thread.start()

    @property
    def ready(self):
        with self.lock:
            return (not self.closed and not self.failure and self.bound and self.frame is not None and
                self.worker_revision==self.match.get('loadout_revision',1) and
                self.last_seen is not None and self.clock()-self.last_seen<=3)

    def configure_match(self,match):
        with self.lock:
            if match['id']!=self.match['id']:
                raise ValueError('runtime match changed')
            if match.get('loadout_revision',1)!=self.match.get('loadout_revision',1):
                if self.loadout_locked:
                    raise ValueError('runtime loadout already locked')
                self.match=copy.deepcopy(match)

    def set_active(self,active):
        with self.lock:
            self.play_enabled=bool(active) and self.ready
            self.loadout_locked=self.loadout_locked or self.play_enabled
            if self.last_seen is None:
                if self.clock()-self.created>120:
                    self.failure='WORKER_START_TIMEOUT'
            elif self.clock()-self.last_seen>15 and not self.outcome:
                self.failure='WORKER_LOST'

    def worker_exchange(self,body):
        with self.lock:
            if self.closed:
                raise SyncError('native runtime closed')
            if body.get('match_id')!=self.match['id'] or body.get('adapter')!='world-sync-v1':
                raise SyncError('wrong native worker match or adapter')
            if type(body.get('bound')) is not bool:
                raise SyncError('invalid worker readiness')
            ack=integer(body.get('ack_input',0),self.applied_order,self.queued_order)
            revision=integer(body.get('loadout_revision',1),1,self.match.get('loadout_revision',1))
            raw_events=body.get('events',[])
            if not isinstance(raw_events,list) or len(raw_events)>64:
                raise SyncError('native event batch limit')
            additions=[]
            expected=self.received_event+1
            for event in map(battle_event,raw_events):
                if event['seq']<expected:
                    continue
                if event['seq']!=expected:
                    raise SyncError('native event sequence gap')
                additions.append(event)
                expected+=1
            if len(self.events)+len(additions)>4096:
                self.failure='WORKER_EVENT_BACKLOG'
                raise SyncError('native event backlog limit')
            frame=snapshot(body['snapshot']) if 'snapshot' in body else None
            if frame and self.frame and frame['tick']<self.frame['tick']:
                raise SyncError('stale native frame')
            self.last_seen=self.clock()
            self.bound=body['bound']
            self.worker_revision=revision
            self.applied_order=ack
            for order,envelope in list(self.source_commands.items()):
                if order<=ack:
                    self.input_acks[envelope['user_id']]=max(self.input_acks[envelope['user_id']],envelope['command']['seq'])
                    del self.source_commands[order]
            self.commands=[command for command in self.commands if command['seq']>ack]
            self.events.extend(additions)
            self.received_event=expected-1
            for event in additions:
                if event['kind']=='outcome':
                    self.outcome=event
            if frame:
                self.frame=frame
            return copy.deepcopy(dict(match_id=self.match['id'],host=self.match['humans'][0]['user_id'],
                control_sync_connected=self.play_enabled,
                status='completed' if self.outcome else ('active' if self.play_enabled else 'paused'),
                received_event=self.received_event,acked_input=ack,commands=self.commands[:64],
                snapshot=None,events=[],outcome=self.outcome,lineup=self.match['lineup'],
                loadout_revision=self.match.get('loadout_revision',1),loadout_locked=self.loadout_locked,
                loadout_sync=self.match.get('loadout_sync',False)))

    def step(self,dt,batch):
        with self.lock:
            if self.failure or self.closed:
                raise RuntimeError('native runtime unavailable')
            for envelope in batch:
                order=envelope['order']
                if order<=self.queued_order:
                    continue
                if order!=self.queued_order+1:
                    raise SyncError('runtime global input sequence gap')
                command=dict(envelope['command'],seq=order,actor=envelope['actor'])
                self.commands.append(command)
                self.source_commands[order]=copy.deepcopy(envelope)
                self.queued_order=order
            if self.frame is None:
                return None
            # Input acks may progress between two equal-tick snapshots. Returning
            # None for entirely unchanged output keeps the outer scheduler idle.
            marker=(self.frame['tick'],self.received_event,tuple(sorted(self.input_acks.items())))
            if marker==getattr(self,'_last_marker',None):
                return None
            self._last_marker=marker
            result=dict(snapshot=copy.deepcopy(self.frame),events=copy.deepcopy(self.events),acked_inputs=dict(self.input_acks))
            self.events=[]
            self.delivered_tick=self.frame['tick']
            return result

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.closed=True
            self.play_enabled=False
        # Avoid blocking the HTTP/simulation lock on ADB process cleanup.
        threading.Thread(target=self._stop_worker,args=(self,),daemon=True,name='frxy-native-stop').start()

    def status(self):
        with self.lock:
            return dict(match_id=self.match['id'],ready=self.ready,closed=self.closed,failure=self.failure,
                native_tick=self.frame['tick'] if self.frame else 0,native_event_seq=self.received_event,
                native_ack_order=self.applied_order,queued_order=self.queued_order,
                pending_commands=len(self.commands),input_acks=dict(self.input_acks),
                play_enabled=self.play_enabled,
                humans=[{key:entity.get(key) for key in ('id','hero_id','camp','position','hp','skills')} for entity in (self.frame or {}).get('entities',[])
                    if entity['id'] in {p['id'] for p in self.match['humans']}])

class NativeRuntimeFactory:
    def __init__(self,supported_heroes,start_worker,stop_worker):
        self.heroes=supported_heroes
        self.start_worker=start_worker
        self.stop_worker=stop_worker
        self.runtimes={}
        self.lock=threading.RLock()

    def __call__(self,match):
        with self.lock:
            existing=self.runtimes.get(match['id'])
            if existing and not existing.closed:
                return existing
            if any(not runtime.closed for runtime in self.runtimes.values()):
                raise RuntimeUnavailable('NATIVE_WORKER_CAPACITY')
            if not {entry['hero_id'] for entry in match['lineup']}<=set(self.heroes):
                raise RuntimeUnavailable('SERVER_RUNTIME_ROSTER_UNSUPPORTED')
            self.runtimes={key:value for key,value in self.runtimes.items() if not value.closed}
            runtime=NativeRuntime(match,self.heroes,self.start_worker,self.stop_worker)
            self.runtimes[match['id']]=runtime
            return runtime

    def worker_exchange(self,body,authorization):
        if not isinstance(body,dict):
            raise SyncError('invalid worker body')
        match_id=body.get('match_id')
        if not isinstance(match_id,str):
            raise WorkerAuthenticationError('trusted worker credential required')
        with self.lock:
            runtime=self.runtimes.get(match_id)
        if runtime is None or not hmac.compare_digest(authorization,'Bearer '+runtime.token):
            raise WorkerAuthenticationError('trusted worker credential required')
        return runtime.worker_exchange(body)
