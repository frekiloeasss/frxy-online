
import sys,types

_mv=types.ModuleType('local_offline_catalog')
sys.modules['local_offline_catalog']=_mv
exec(compile(__frxy_source__('local_offline_catalog.py'),'local_offline_catalog.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_phone_battle')
sys.modules['local_phone_battle']=_mv
exec(compile(__frxy_source__('local_phone_battle.py'),'local_phone_battle.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_team_lanes')
sys.modules['local_team_lanes']=_mv
exec(compile(__frxy_source__('local_team_lanes.py'),'local_team_lanes.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_virtual_network')
sys.modules['local_virtual_network']=_mv
exec(compile(__frxy_source__('local_virtual_network.py'),'local_virtual_network.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_player_profile')
sys.modules['local_player_profile']=_mv
exec(compile(__frxy_source__('local_player_profile.py'),'local_player_profile.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_offline_assets')
sys.modules['local_offline_assets']=_mv
exec(compile(__frxy_source__('local_offline_assets.py'),'local_offline_assets.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_offline_gateway')
sys.modules['local_offline_gateway']=_mv
exec(compile(__frxy_source__('local_offline_gateway.py'),'local_offline_gateway.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_phone_rooms')
sys.modules['local_phone_rooms']=_mv
exec(compile(__frxy_source__('local_phone_rooms.py'),'local_phone_rooms.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_phone_lane_rules')
sys.modules['local_phone_lane_rules']=_mv
exec(compile(__frxy_source__('local_phone_lane_rules.py'),'local_phone_lane_rules.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_phone_lan')
sys.modules['local_phone_lan']=_mv
exec(compile(__frxy_source__('local_phone_lan.py'),'local_phone_lan.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_phone_lane_merge')
sys.modules['local_phone_lane_merge']=_mv
exec(compile(__frxy_source__('local_phone_lane_merge.py'),'local_phone_lane_merge.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_offline_resources')
sys.modules['local_offline_resources']=_mv
exec(compile(__frxy_source__('local_offline_resources.py'),'local_offline_resources.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_variant_entry')
sys.modules['local_variant_entry']=_mv
exec(compile(__frxy_source__('local_variant_entry.py'),'local_variant_entry.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_surrender')
sys.modules['local_surrender']=_mv
exec(compile(__frxy_source__('local_surrender.py'),'local_surrender.py','exec'),_mv.__dict__)

_mv=types.ModuleType('local_solo_lanes')
sys.modules['local_solo_lanes']=_mv
exec(compile(__frxy_source__('local_solo_lanes.py'),'local_solo_lanes.py','exec'),_mv.__dict__)

_offline_resources=sys.modules['local_offline_resources']

sys.modules['local_phone_lane_merge'].enable()
sys.modules['local_surrender'].enable()
sys.modules['local_solo_lanes'].enable()

LOCAL_CLIENT_REVISION='20260908-online-merged-r18'
sys.modules['local_variant_entry'].enable(globals(), False)
