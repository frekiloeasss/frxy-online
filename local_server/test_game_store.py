import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from server import create_app
from game_store import GameStore
from gateway import serve, message, frame, read_frame
from test_gateway import FragmentedSocket
from bson import BSON


class LocalWire(FragmentedSocket):
    def __init__(self,data):
        super().__init__(data)
        self.sent=b''
    def settimeout(self,value):pass
    def sendall(self,data):self.sent+=data


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/'accounts.db'
        self.app=create_app(self.path)
        self.a=self.app.test_client();self.b=self.app.test_client()
        for client,name in [(self.a,'alice'),(self.b,'bobby')]:
            body=dict(username=name,password='test-only-password')
            client.post('/api/register',json=body);client.post('/api/login',json=body)
        self.store=GameStore(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_illya_extra_forms_are_owned_persistent_and_account_scoped(self):
        self.store.save_heroes(1,[144],144)
        self.assertEqual(self.store.role(1)['heroes'],[144,147,148])
        self.assertEqual(GameStore(self.path).role(1)['heroes'],[144,147,148])
        self.assertEqual(self.store.role(2)['heroes'],[19,35,40])
        for hero in (147,148):
            self.store.select_hero(1,hero)
            self.assertEqual(self.store.role(1)['display_hero'],hero)
        with self.assertRaises(ValueError): self.store.select_hero(2,147)

    def test_isolation_assets_and_restart(self):
        a=self.a.get('/api/game/profile').json['role']
        b=self.b.get('/api/game/profile').json['role']
        self.assertNotEqual(a['num_id'],b['num_id'])
        self.a.post('/api/game/heroes',json=dict(heroes=[19],display_hero=19,user_id=b['user_id']))
        self.assertEqual(self.b.get('/api/game/profile').json['role']['heroes'],[19,35,40])
        self.assertEqual(GameStore(self.path).role(a['user_id'])['heroes'],[19])
        self.assertEqual(self.a.post('/api/game/heroes',json=dict(heroes=[19],display_hero=40)).status_code,400)
        self.a.post('/api/profile',json={'nickname':'本地玩家'})
        self.assertEqual(self.store.properties(a['user_id'])['name'],'本地玩家'.encode())

    def test_grant_collab_heroes_preserves_existing_selection_and_other_account(self):
        heroes = [98,99,100,131,147,148]
        before = self.store.role(1)
        self.store.save_favorites(1,[35,19])
        self.store.grant_heroes(1,heroes)
        after = self.store.grant_heroes(1,heroes)
        self.assertEqual(set(after['heroes']),set(before['heroes']+heroes))
        self.assertEqual(after['display_hero'],35)
        self.assertEqual(after['favorites'],[35,19])
        self.assertEqual(self.store.role(2)['heroes'],[19,35,40])
        with self.assertRaises(ValueError):self.store.grant_heroes(1,[99999])

    def test_one_use_expired_forged_and_revoked_tickets(self):
        t=self.a.post('/api/game/ticket',json={}).json['ticket'].encode()
        identity=self.store.consume_ticket(t)
        self.assertTrue(self.store.session_valid(identity))
        with self.assertRaises(ValueError):self.store.consume_ticket(t)
        with self.assertRaises(ValueError):self.store.consume_ticket(b'forged')
        expired=self.a.post('/api/game/ticket',json={}).json['ticket'].encode()
        with self.store.connect() as db:
            db.execute('UPDATE game_tickets SET expires=0')
        with self.assertRaises(ValueError):self.store.consume_ticket(expired)
        revoked=self.a.post('/api/game/ticket',json={}).json['ticket'].encode()
        self.a.post('/api/logout',json={})
        self.assertFalse(self.store.session_valid(identity))
        with self.assertRaises(ValueError):self.store.consume_ticket(revoked)
        self.assertEqual(self.a.post('/api/game/ticket',json={}).status_code,401)
        self.assertEqual(self.a.post('/api/game/launch',json={}).status_code,401)

    def test_native_favorites_persist_and_reject_unowned(self):
        from gateway import asset_reply, rpc_index
        user = self.a.get('/api/game/profile').json['role']['user_id']
        req = message('AreaMessage',id=('avtr%012d'%user).encode())
        req.param.oper=44
        values=req.param.dict.item.add()
        for h in [35,40]: values.dict.item.add().value.ivalue=h
        req.method.index=rpc_index('set_favor_hero_list')
        packet=asset_reply(req,self.store,user)
        self.assertTrue(packet)
        fresh=GameStore(self.path)
        self.assertEqual(fresh.properties(user)['favor_hero_list'],[35,40])
        self.assertEqual(fresh.role(user)['display_hero'],35)
        fresh.select_hero(user,40)
        self.assertEqual(fresh.role(user)['display_hero'],40)
        self.assertEqual(self.b.get('/api/game/profile').json['role']['display_hero'],19)
        for invalid in [[],[35,35],[True],[999],['35']]:
            with self.assertRaises(ValueError):fresh.save_favorites(user,invalid)
        self.assertEqual(fresh.role(user)['favorites'],[35,40])
        fresh.save_heroes(user,[19],19)
        self.assertEqual(fresh.role(user)['favorites'],[19])

    def test_launch_uses_authenticated_identity(self):
        with patch('game_launch.launch') as launch:
            result=self.a.post('/api/game/launch',json={'user_id':2})
        self.assertEqual(result.status_code,200)
        identity=self.store.consume_ticket(launch.call_args.args[0].encode())
        self.assertEqual(identity['user_id'],self.a.get('/api/me').json['id'])

    def test_gateway_rejects_admission_before_entity_creation(self):
        wire=LocalWire(frame(2,message('ConnectServerRequest',type=0,clientid=b'forged')))
        with self.assertRaises(ValueError):serve(wire,'both',self.store)
        self.assertEqual(wire.sent,b'')

    def test_gateway_sends_only_authenticated_role_assets(self):
        ticket=self.b.post('/api/game/ticket',json={}).json['ticket'].encode()
        self.b.post('/api/game/heroes',json={'heroes':[40],'display_hero':40})
        wire=LocalWire(frame(2,message('ConnectServerRequest',type=0,clientid=ticket)))
        serve(wire,'both',self.store)
        output=FragmentedSocket(wire.sent)
        self.assertEqual(read_frame(output)[0],2)
        read_frame(output)
        index,payload=read_frame(output)
        entity=message('EntityInfo');entity.ParseFromString(payload)
        props=BSON(entity.info).decode()
        self.assertEqual(index,3)
        self.assertEqual(props['num_id'],self.b.get('/api/game/profile').json['role']['num_id'])
        self.assertEqual(props['herolist'],[40])
        self.assertEqual(len(entity.id),16)
        self.assertFalse(self.store.connected())


if __name__=='__main__':unittest.main()
