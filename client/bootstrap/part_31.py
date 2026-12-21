
import sys, types
_r26mod=types.ModuleType('local_loadout')
_r26mod.__file__='client_loadout.py'
sys.modules['local_loadout']=_r26mod
exec(compile(__frxy_source__('client_loadout.py'),'client_loadout.py','exec'),_r26mod.__dict__)

import sys, types
_r26mod=types.ModuleType('local_selection_loadout')
_r26mod.__file__='client_selection_loadout.py'
sys.modules['local_selection_loadout']=_r26mod
exec(compile(__frxy_source__('client_selection_loadout.py'),'client_selection_loadout.py','exec'),_r26mod.__dict__)

LOCAL_CLIENT_REVISION='20261025-selection-r26-final'
