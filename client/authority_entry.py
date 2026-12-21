# coding: utf-8
"""Operator-configured local launch; credentials are supplied at runtime."""
import json
import os
DOCS='/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/'
def install():
    import moba
    import local_battle_sync as battle
    launched=[False]
    def poll():
        if launched[0]:
            return
        path=DOCS+'authority_player_config.json'
        if not os.path.isfile(path) or moba.avatar is None:
            moba.callback(1,poll)
            return
        with open(path,'rb') as stream:
            config=json.load(stream)
        if config.get('authority')!='server-authority-v1' or config.get('server_worker'):
            raise ValueError('invalid authority player configuration')
        import local_r29_entry
        local_r29_entry.enable()
        launched[0]=True
        with open(DOCS+'authority_release_status.json','wb') as stream:
            stream.write(json.dumps(dict(version_code=40,revision='20261103-r40-battle-sync',authority='server-authority-v1',player_host=False)).encode('utf8'))
        battle.launch(config)
    moba.callback(2,poll)
