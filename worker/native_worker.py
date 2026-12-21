# coding: utf-8
"""Server-owned NeoX worker probe; no player publishes simulation state."""
import json
import os
import time
DOCS='/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/'

def stop_actor(entity):
    from common_data import GameControllerData as GD
    x, _, z = entity.position
    entity.sync_move_yaw = GD.YAW_STOP_FLAG
    # Clear the old movement target and cancel native pathfinding as well as
    # changing animation state. Otherwise a native update can resume roaming.
    entity.hero_update_pos(x, GD.YAW_STOP_FLAG, z, entity.yaw)
    entity.stop_move(do_idle=True)


def install():
    import moba
    import local_battle_sync as battle
    import local_world_sync as world
    original_connection=battle.BattleConnection
    class WorkerConnection(original_connection):
        def __init__(self,config):
            original_connection.__init__(self,config)
            self.worker_token=config['worker_token']
        def exchange(self,payload):
            from httplib import HTTPConnection
            import socket
            if self.connection is None:
                self.connection=HTTPConnection(self.host,self.port,timeout=2)
                self.connection.connect()
                self.connection.sock.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
                self.connections+=1
            if payload.get('events'):
                payload=dict(payload)
                payload['events']=battle._bounded_reliable_events(payload['events'])
            data=json.dumps(payload,separators=(',',':')).encode('utf8')
            self.connection.request('POST','/api/battle/exchange',data,
                {'Content-Type':'application/json','Authorization':'Bearer '+self.worker_token})
            response=self.connection.getresponse()
            raw=response.read(2097153)
            self.persistent=not response.will_close
            if response.will_close:
                self.close_http()
            if response.status!=200 or len(raw)>2097152:
                raise ValueError('native worker channel failed')
            return json.loads(raw),len(data),len(raw)
    battle.BattleConnection=WorkerConnection
    original_apply=world.WorldSync.apply
    def apply(sync,response):
        if not sync.config.get('server_worker'):
            raise RuntimeError('server worker adapter cannot run a player client')
        commands=response.get('commands',[])
        if not commands:
            return original_apply(sync,response)
        previous=sync.remote
        try:
            for command in commands:
                if command['seq']<=sync.ack:
                    continue
                actor=next(p for p in sync.config['lineup'] if p['id']==command['actor'] and p.get('user_id'))
                sync.remote=actor
                current=dict(response)
                current['commands']=[command]
                if command.get('kind')=='move':
                    import math
                    dx,_,dz=command['direction']
                    if actor['id']==sync.me['id'] or not (dx or dz):
                        current['commands']=[]
                        original_apply(sync,current)
                        entity=sync.entities[actor['id']]
                        if dx or dz:
                            # The local avatar is driven by the native input state machine.
                            entity._roaming(math.atan2(dx,dz))
                        else:
                            stop_actor(entity)
                        sync.ack=command['seq']
                        continue
                original_apply(sync,current)
        finally:
            sync.remote=previous
    world.WorldSync.apply=apply
    original_status=world.WorldSync.write_status
    def status(sync):
        original_status(sync)
        if not sync.bound or not sync.running or sync.outcome:
            return
        from common_script.consts import const_sk_mgr
        slots={name:getattr(const_sk_mgr,name) for name in dir(const_sk_mgr) if name.startswith('INPUT_KEY_') and isinstance(getattr(const_sk_mgr,name),int)}
        humans=[]
        for entry in sync.config['lineup']:
            if not entry.get('user_id'):
                continue
            entity=sync.entities.get(entry['id'])
            if entity is None:
                continue
            skills={}
            for button in set(slots.values()):
                try:
                    values=entity.input_mgr.get_skill_on_btn(button)
                    if values:
                        skills[str(button)]=list(values)
                except (KeyError,ValueError,AttributeError,TypeError):
                    pass
            humans.append(dict(actor=entry['id'],hero_id=entry['hero_id'],skills=skills))
        with open(DOCS+'server_worker_status.json','wb') as stream:
            stream.write(json.dumps(dict(match_id=sync.config['match_id'],slots=slots,humans=humans)).encode('utf8'))
    world.WorldSync.write_status=status
    launched=[False]
    def poll():
        if launched[0]:
            return
        path=DOCS+'server_worker_config.json'
        try:
            if not os.path.isfile(path) or moba.avatar is None:
                moba.callback(1,poll)
                return
            with open(path,'rb') as stream:
                config=json.load(stream)
            if config.get('server_worker') is not True or config.get('url')!='http://127.0.0.1:18765':
                raise ValueError('invalid local worker configuration')
            import local_r29_entry
            local_r29_entry.enable()
            launched[0]=True
            battle.launch(config)
            print('[SERVER_NATIVE_WORKER_LAUNCH] '+config['match_id'])
        except Exception:
            import traceback
            with open(DOCS+'server_worker_error.txt','wb') as stream:
                stream.write(traceback.format_exc().encode('utf8'))
            raise
    moba.callback(2,poll)
