import unittest
from bson import BSON
from game_store import GameStore, SKINS, HERO_IDS
from gateway import asset_reply, message, rpc_index
import test_game_store as account_tests


class SkinTests(unittest.TestCase):
    # Reuse only account setup; tests below cover skin-specific behavior.
    setUp = account_tests.BindingTests.setUp
    tearDown = account_tests.BindingTests.tearDown
    def test_skin_import_is_validated_and_account_isolated(self):
        self.store.save_heroes(1,sorted(HERO_IDS),92)
        self.store.grant_skins(1,list(SKINS))
        original = GameStore(self.path).role(1)['skins']
        self.assertEqual({s['item_id'] for s in original},set(SKINS))
        self.assertEqual(len(original),len(SKINS))
        # Re-import is idempotent, including acquisition times.
        self.assertEqual(self.store.grant_skins(1,list(SKINS))['skins'],original)
        self.assertEqual(self.store.role(2)['skins'],[])
        with self.assertRaises(ValueError): self.store.grant_skins(2,[169202])
        with self.assertRaises(ValueError): self.store.grant_skins(1,[99999999])
        with self.assertRaises(ValueError): self.store.grant_skins(1,[169202,169202])
        with self.assertRaises(ValueError): self.store.grant_skins(2,[1613101])
        with self.assertRaises(ValueError): self.store.grant_skins(1,[True])
        self.assertEqual(self.store.role(1)['skins'],original)

    def test_unverified_appearance_does_not_block_owned_skin(self):
        self.assertFalse(SKINS[161901]['ordinary_model_loaded'])
        self.store.grant_skins(1,[161901])
        self.store.select_skin(1,19,19001)
        self.assertEqual(GameStore(self.path).role(1)['equipped_skins'],{19:19001})
        self.assertEqual(self.store.skin_properties(1)['fashions'],{'19':{'19001':1}})

    def test_skin_equip_persists_and_rejects_cross_hero_or_unowned(self):
        self.store.save_heroes(1,[19,92,110],92)
        self.store.grant_skins(1,[169202])
        self.store.select_skin(1,92,92002)
        props=GameStore(self.path).properties(1)
        self.assertEqual(props['hero_dress_map']['92']['dress_fashion'],92002)
        self.assertEqual(BSON(BSON.encode(props)).decode()['fashions']['92'],{'92002':1})
        for hero,fashion in [(19,92002),(110,110001),(92,True),(92,-1)]:
            with self.assertRaises(ValueError): self.store.select_skin(1,hero,fashion)
        self.store.select_skin(1,92,0)
        self.assertEqual(self.store.skin_properties(1)['hero_dress_map'],{})

    def test_native_skin_rpc_persists_and_rejects_foreign_avatar(self):
        self.store.save_heroes(1,[92],92)
        self.store.grant_skins(1,[169202])
        req=message('AreaMessage',id=b'avtr000000000001')
        req.method.index=rpc_index('put_on_dress')
        for value in (92,92002,0,92002): req.param.dict.item.add().value.ivalue=value
        req.param.dict.item.add().value.svalue=b''
        response=asset_reply(req,self.store,1)
        reply=message('EntityMessage');reply.ParseFromString(response[6:])
        self.assertTrue(BSON(reply.parameters).decode()['__args'][0]['ok'])
        self.assertEqual(GameStore(self.path).role(1)['equipped_skins'],{92:92002})
        req.param.dict.item[3].value.ivalue=92001
        response=asset_reply(req,self.store,1)
        reply.ParseFromString(response[6:])
        self.assertFalse(BSON(reply.parameters).decode()['__args'][0]['ok'])
        req.id=b'avtr000000000002'
        with self.assertRaises(ValueError): asset_reply(req,self.store,1)


if __name__=='__main__': unittest.main()
