
# R30 independently registered online-update client.
import sys, types
LOCAL_SERVER_IP='202.104.24.74'
LOCAL_CLIENT_REVISION='20261103-r40-battle-sync'
_r30_module=types.ModuleType('local_online_update')
_r30_module.__file__='client_online_update.py'
sys.modules['local_online_update']=_r30_module
exec(compile(__frxy_source__('client_online_update.py'),'client_online_update.py','exec'),_r30_module.__dict__)
_r30_module.attach(globals(),version_code=40,revision='20261103-r40-battle-sync',channel='stable')
