"""Routing tests only; actual NeoX execution is measured separately."""
import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

class WorkerRoutingTests(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('native_worker_test',Path(__file__).with_name('native_worker.py'))
        self.module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.calls=[]
        def original(sync,response):
            for command in response.get('commands',[]):
                self.calls.append((sync.remote['id'],command['seq']))
                sync.ack=command['seq']
        self.world=types.SimpleNamespace(WorldSync=type('WorldSync',(),{'apply':original,'write_status':lambda sync:None}))
        battle=types.SimpleNamespace(BattleConnection=type('BattleConnection',(),{}))
        self.moba=types.SimpleNamespace(callback=lambda *args:None)
        with patch.dict(sys.modules,moba=self.moba,local_battle_sync=battle,local_world_sync=self.world):
            self.module.install()
        self.players=[dict(id=1,user_id=1),dict(id=6,user_id=2)]
        self.sync=types.SimpleNamespace(config={'server_worker':True,'lineup':self.players},remote=self.players[1],ack=0)
        self.sync.me=self.players[0]
        self.local_moves=[]
        self.sync.entities={}
        for actor in (1,6):
            self.sync.entities[actor]=types.SimpleNamespace(
                _roaming=lambda yaw:self.local_moves.append(yaw), position=(2,3,4), yaw=.25,
                hero_update_pos=lambda *args, actor=actor:self.local_moves.append((actor,args)),
                stop_move=lambda do_idle, actor=actor:self.local_moves.append((actor,do_idle)))
    def test_both_player_entities_are_executed_and_retries_do_not_duplicate(self):
        response={'commands':[dict(seq=1,actor=1),dict(seq=2,actor=6)]}
        self.world.WorldSync.apply(self.sync,response)
        self.assertEqual(self.calls,[(1,1),(6,2)])
        self.assertIs(self.sync.remote,self.players[1])
        self.world.WorldSync.apply(self.sync,response)
        self.assertEqual(self.calls,[(1,1),(6,2)])
    def test_normal_player_config_cannot_use_trusted_worker_adapter(self):
        self.sync.config['server_worker']=False
        with self.assertRaises(RuntimeError):
            self.world.WorldSync.apply(self.sync,{'commands':[]})
    def test_invalid_actor_does_not_change_remote_binding(self):
        with self.assertRaises(StopIteration):
            self.world.WorldSync.apply(self.sync,{'commands':[dict(seq=1,actor=99)]})
        self.assertIs(self.sync.remote,self.players[1])
    def test_local_actor_uses_native_input_state_machine(self):
        gd=types.SimpleNamespace(YAW_STOP_FLAG=10)
        common=types.SimpleNamespace(GameControllerData=gd)
        commands=[dict(seq=1,actor=1,kind='move',direction=[1,0,0]),
                  dict(seq=2,actor=1,kind='move',direction=[0,0,0]),
                  dict(seq=3,actor=6,kind='move',direction=[0,0,0])]
        with patch.dict(sys.modules,common_data=common):
            self.world.WorldSync.apply(self.sync,{'commands':commands})
        self.assertAlmostEqual(self.local_moves[0],1.5707963267948966)
        self.assertEqual(self.local_moves[1:],[(1,(2,10,4,.25)),(1,True),(6,(2,10,4,.25)),(6,True)])
        self.assertTrue(all(entity.sync_move_yaw==10 for entity in self.sync.entities.values()))
        self.assertEqual(self.sync.ack,3)

if __name__=='__main__':
    unittest.main()
