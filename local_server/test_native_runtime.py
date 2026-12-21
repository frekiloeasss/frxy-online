import unittest
from native_runtime import NativeRuntimeFactory,WorkerAuthenticationError
from server_authority import ServerAuthority,ADAPTER
from rooms import Rooms

class NativeRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.rooms=Rooms()
        for uid in (1,2):
            role=dict(user_id=uid,num_id=uid+10000,nickname=str(uid),display_hero=19 if uid==1 else 35,heroes=[19,35])
            if uid==1:
                room=self.rooms.create(role)
            else:
                room=self.rooms.join(role,room['code'])
        for uid in (1,2):
            room=self.rooms.state(uid)
            self.rooms.ready(uid,True,room['revision'])
        self.match=self.rooms.state(1)['match']
        self.factory=NativeRuntimeFactory(range(1,20000),lambda runtime:None,lambda runtime:None)
        self.now=0
        self.service=ServerAuthority(self.rooms,self.factory,clock=lambda:self.now)
        self.addCleanup(self.service.close)
    def player(self,uid,**extra):
        return self.service.exchange(uid,dict(match_id=self.match['id'],adapter=ADAPTER,bound=True,**extra))
    def worker(self,tick,ack=0,events=None):
        runtime=self.factory.runtimes[self.match['id']]
        return self.factory.worker_exchange(dict(match_id=self.match['id'],adapter='world-sync-v1',bound=True,
            ack_input=ack,snapshot=dict(tick=tick,game_time=tick*.05,entities=[dict(id=1,hero_id=19,camp=1,position=[0,0,0],yaw=0,hp=500)]),
            events=events or []),'Bearer '+runtime.token)
    def test_warmup_is_retained_and_ack_waits_for_native_execution(self):
        cmd=dict(seq=1,kind='move',direction=[1,0,0])
        self.assertEqual(self.player(1,commands=[cmd])['status'],'paused')
        self.player(2,commands=[cmd])
        self.assertEqual(len(self.factory.runtimes),1)
        self.worker(1)
        self.now=.04
        self.service.advance()
        self.assertEqual(self.player(1)['acked_input'],0)
        sent=self.worker(2)
        self.assertEqual([c['seq'] for c in sent['commands']],[1,2])
        self.assertEqual({c['actor'] for c in sent['commands']},{p['id'] for p in self.match['humans']})
        self.worker(3,ack=1)
        self.now=.08
        self.service.advance()
        self.assertEqual(self.player(1)['acked_input'],1)
        self.assertEqual(self.player(2)['acked_input'],0)
        self.worker(4,ack=2)
        self.now=.12
        self.service.advance()
        self.assertEqual(self.player(2)['acked_input'],1)
        self.assertEqual(self.service.sessions[self.match['id']]['pending'],[])
    def test_worker_requires_separate_credential(self):
        self.player(1)
        with self.assertRaises(WorkerAuthenticationError):
            self.factory.worker_exchange(dict(match_id=self.match['id']),'Bearer invalid')
        with self.assertRaises(WorkerAuthenticationError):
            self.factory.worker_exchange(dict(match_id={}), 'Bearer invalid')
    def test_player_actor_field_cannot_select_another_actor(self):
        self.player(1,commands=[dict(seq=1,kind='move',direction=[1,0,0],actor=999)])
        session=self.service.sessions[self.match['id']]
        self.assertEqual(session['pending'][0]['actor'],session['players'][1])
        self.assertNotIn('actor',session['pending'][0]['command'])
    def test_missing_peer_pauses_the_native_runtime(self):
        self.player(1)
        self.player(2)
        self.worker(1)
        self.now=.04
        self.service.advance()
        self.assertTrue(self.worker(2)['control_sync_connected'])
        self.now=3
        self.service.advance()
        self.assertFalse(self.worker(3)['control_sync_connected'])

if __name__=='__main__':
    unittest.main()
