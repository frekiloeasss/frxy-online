
# Reviewed R29 independent authored modules.
import sys, types

_r29_module=types.ModuleType('local_movement_visual')
_r29_module.__file__='client_movement_visual.py'
sys.modules['local_movement_visual']=_r29_module
exec(compile(__frxy_source__('client_movement_visual.py'),'client_movement_visual.py','exec'),_r29_module.__dict__)

_r29_module=types.ModuleType('local_npc_movement_visual')
_r29_module.__file__='client_npc_movement_visual.py'
sys.modules['local_npc_movement_visual']=_r29_module
exec(compile(__frxy_source__('client_npc_movement_visual.py'),'client_npc_movement_visual.py','exec'),_r29_module.__dict__)

_r29_module=types.ModuleType('local_teammate_motion')
_r29_module.__file__='client_teammate_motion.py'
sys.modules['local_teammate_motion']=_r29_module
exec(compile(__frxy_source__('client_teammate_motion.py'),'client_teammate_motion.py','exec'),_r29_module.__dict__)

_r29_module=types.ModuleType('local_presentation')
_r29_module.__file__='client_presentation.py'
sys.modules['local_presentation']=_r29_module
exec(compile(__frxy_source__('client_presentation.py'),'client_presentation.py','exec'),_r29_module.__dict__)

_r29_module=types.ModuleType('local_npc_completion')
_r29_module.__file__='client_npc_completion.py'
sys.modules['local_npc_completion']=_r29_module
exec(compile(__frxy_source__('client_npc_completion.py'),'client_npc_completion.py','exec'),_r29_module.__dict__)

_r29_module=types.ModuleType('local_r29_entry')
_r29_module.__file__='client_entry.py'
sys.modules['local_r29_entry']=_r29_module
exec(compile(__frxy_source__('client_entry.py'),'client_entry.py','exec'),_r29_module.__dict__)

sys.modules['local_r29_entry'].attach()

LOCAL_CLIENT_REVISION='20261027-r29-npc-v4-final'
