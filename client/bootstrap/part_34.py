
_r38_original_endpoint = _local_server_ip
def _r38_endpoint():
    import os, json
    try:
        with open('/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents/authority_player_config.json','rb') as stream:
            configured = json.load(stream)
        if configured.get('authority') == 'server-authority-v1' and configured.get('url') == 'http://127.0.0.1:18765':
            return '127.0.0.1'
    except (IOError, ValueError, TypeError, AttributeError):
        pass
    return _r38_original_endpoint()
_local_server_ip = _r38_endpoint

import sys,types
_authority_player=types.ModuleType('local_authority_player')
sys.modules['local_authority_player']=_authority_player
exec(compile(__frxy_source__('authority_entry.py'),'authority_entry.py','exec'),_authority_player.__dict__)
_authority_player.install()
