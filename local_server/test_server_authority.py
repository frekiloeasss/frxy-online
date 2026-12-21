"""Boundary tests with a fake runtime, not native skill/gameplay validation."""
import tempfile
import unittest
from pathlib import Path
from rooms import Rooms, RoomError
from battle_sync import SyncError
from authority_app import create_authority_app
from server_authority import ServerAuthority, RuntimeUnavailable, ADAPTER

class FakeRuntime:
    authority=ADAPTER
    ready=True
    supported_heroes=set(range(1,20000))
    def __init__(self,match):
        self.tick=0
        self.calls=[]
        self.closed=False
    def step(self,dt,commands):
        self.tick+=1
        self.calls.append((dt,commands))
        return dict(snapshot=dict(tick=self.tick,game_time=self.tick*dt,
            entities=[dict(id=1,hero_id=19,camp=1,position=[0,0,0],yaw=0,hp=500)]),events=[])
    def close(self):
        self.closed=True

class AuthorityTests(unittest.TestCase):
    def setUp(self):
        self.now=0
        self.rooms=Rooms(clock=lambda:self.now)
        self.roles={uid:dict(user_id=uid,num_id=10000+uid,nickname=str(uid),display_hero=hero,heroes=[19,35]) for uid,hero in ((1,19),(2,35))}
        room=self.rooms.create(self.roles[1])
        self.rooms.join(self.roles[2],room['code'])
        for uid in (1,2):
            room=self.rooms.state(uid)
            self.rooms.ready(uid,True,room['revision'])
        self.mid=self.rooms.state(1)['match']['id']
        self.service=ServerAuthority(self.rooms,FakeRuntime,clock=lambda:self.now)
        self.addCleanup(self.service.close)
    def exchange(self,uid,**kwargs):
        return self.service.exchange(uid,dict(match_id=self.mid,adapter=ADAPTER,bound=True,**kwargs))
    def test_both_players_send_commands_and_neither_publishes_state(self):
        for uid in (1,2):
            self.exchange(uid,commands=[dict(seq=1,kind='move',direction=[1,0,0])])
            for field in ('snapshot','events','ack_input','outcome'):
                with self.assertRaises(SyncError):
                    self.exchange(uid,**{field:{}})
        self.now=.04
        self.service.advance()
        runtime=self.service.sessions[self.mid]['runtime']
        self.assertEqual({x['user_id'] for x in runtime.calls[0][1]},{1,2})
        expected={p['user_id']:p['id'] for p in self.rooms.state(1)['match']['humans']}
        self.assertEqual({x['user_id']:x['actor'] for x in runtime.calls[0][1]},expected)
        self.assertEqual(self.exchange(1)['acked_input'],1)
        self.assertEqual(self.exchange(2)['acked_input'],1)
        self.assertEqual(self.exchange(1)['snapshot'],self.exchange(2)['snapshot'])
    def test_server_steps_without_player_poll_and_pauses_on_missing_peer(self):
        self.exchange(1)
        self.exchange(2)
        self.now=.04
        self.service.advance()
        self.now=.08
        self.service.advance()
        self.assertEqual(self.exchange(1)['server_tick'],2)
        self.now=3
        self.service.advance()
        self.assertEqual(self.exchange(1)['status'],'paused')
        self.exchange(2)
        self.now=3.04
        self.service.advance()
        self.assertEqual(self.exchange(2)['server_tick'],3)
        self.now=65
        self.service.advance()
        self.assertEqual(self.exchange(1)['status'],'aborted')
    def test_sequence_retries_do_not_duplicate_and_foreign_player_rejected(self):
        command=dict(seq=1,kind='move',direction=[1,0,0])
        self.exchange(1,commands=[command])
        self.exchange(1,commands=[command])
        self.assertEqual(len(self.service.sessions[self.mid]['pending']),1)
        with self.assertRaises(SyncError):
            self.exchange(1,commands=[dict(command,seq=3)])
        with self.assertRaises(RoomError):
            self.exchange(3)
    def test_missing_runtime_fails_closed(self):
        self.service.factory=None
        with self.assertRaisesRegex(RuntimeUnavailable,'SERVER_RUNTIME_UNAVAILABLE'):
            self.exchange(1)
        self.assertFalse(self.service.sessions)
    def test_runtime_failure_never_enables_host_fallback(self):
        self.exchange(1)
        self.exchange(2)
        runtime=self.service.sessions[self.mid]['runtime']
        def broken(*args):
            raise RuntimeError('test simulation failure')
        runtime.step=broken
        self.now=.04
        with self.assertLogs('server_authority',level='ERROR'):
            self.service.advance()
        result=self.exchange(1)
        self.assertEqual(result['status'],'aborted')
        self.assertEqual(result['error'],'SERVER_SIMULATION_FAILED')
        self.assertTrue(runtime.closed)

class AuthorityHTTPTests(unittest.TestCase):
    def test_no_runtime_is_reported_and_no_legacy_adapter_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            app=create_authority_app(Path(folder)/'test.db')
            client=app.test_client()
            caps=client.get('/api/battle/capabilities').json
            self.assertFalse(caps['runtime_factory_configured'])
            self.assertFalse(caps['p2p_enabled'])
            self.assertFalse(caps['legacy_host_fallback'])
            self.assertEqual(client.post('/api/battle/exchange',json={}).status_code,401)

if __name__=='__main__':
    unittest.main()
