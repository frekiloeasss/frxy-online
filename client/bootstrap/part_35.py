
import sys,types
_network_diagnostics=types.ModuleType('local_network_diagnostics')
sys.modules['local_network_diagnostics']=_network_diagnostics
exec(compile(__frxy_source__('client_network_diagnostics.py'),'client_network_diagnostics.py','exec'),_network_diagnostics.__dict__)
