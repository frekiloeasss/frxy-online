# The local login bypasses HomeToBaseState's completion animation. Its CSB
# transition contains placeholder account/hero art and must end once home settles.
_local_resource_home_widget = None
_local_resource_home_ticks = 0
def _local_resource_finish_home_transition():
    global _local_resource_home_widget, _local_resource_home_ticks
    import moba
    try:
        ui = getattr(moba.g_ui_mgr, 'cur_ui', None)
        state = getattr(moba.g_game_ctrl, 'current_state', None)
        if (getattr(moba, 'avatar', None) and ui and
                ui.__class__.__name__ == 'HomeV3Scene' and state and
                state.__class__.__name__ == 'HomeBaseState'):
            if _local_resource_home_widget is not ui.widget:
                _local_resource_home_widget = ui.widget
                _local_resource_home_ticks = 0
            _local_resource_home_ticks += 1
            if _local_resource_home_ticks >= 3:
                overlay = ui.widget.getChildByName('FileNode_fx_trans')
                if overlay and overlay.isVisible():
                    overlay.setVisible(False)
                    print('[LOCAL_RESOURCE_HOME_TRANSITION_FINISHED]')
        else:
            _local_resource_home_widget = None
            _local_resource_home_ticks = 0
    except Exception:
        pass
    moba.callback(1, _local_resource_finish_home_transition)
import moba
moba.callback(1, _local_resource_finish_home_transition)

import sys,types
_nr=types.ModuleType('local_native_rooms')
sys.modules['local_native_rooms']=_nr
exec(compile(__frxy_source__('client_native_rooms.py'),'client_native_rooms.py','exec'),_nr.__dict__)
_nr.enable()

_rd=types.ModuleType('local_resource_download')
sys.modules['local_resource_download']=_rd
exec(compile(__frxy_source__('client_resource_download.py'),'client_resource_download.py','exec'),_rd.__dict__)
_open_local_login=_rd.enable(_open_local_login)

import sys,types

_rtcmod=types.ModuleType('local_peer_transport')
sys.modules['local_peer_transport']=_rtcmod
exec(compile(__frxy_source__('client_peer_transport.py'),'client_peer_transport.py','exec'),_rtcmod.__dict__)

_rtcmod=types.ModuleType('local_rtc_worker')
sys.modules['local_rtc_worker']=_rtcmod
exec(compile(__frxy_source__('client_rtc_worker.py'),'client_rtc_worker.py','exec'),_rtcmod.__dict__)

_rtcmod=types.ModuleType('local_rtc_transport')
sys.modules['local_rtc_transport']=_rtcmod
exec(compile(__frxy_source__('client_rtc_transport.py'),'client_rtc_transport.py','exec'),_rtcmod.__dict__)

_rtcmod.enable()

_wearfix=types.ModuleType('local_skin_wear_fix')
sys.modules['local_skin_wear_fix']=_wearfix
exec(compile(__frxy_source__('client_skin_wear_fix.py'),'client_skin_wear_fix.py','exec'),_wearfix.__dict__)
_wearfix.enable()

_fetterfix=types.ModuleType('local_hero_fetter_fix')
sys.modules['local_hero_fetter_fix']=_fetterfix
exec(compile(__frxy_source__('client_hero_fetter_fix.py'),'client_hero_fetter_fix.py','exec'),_fetterfix.__dict__)
_fetterfix.enable()

_lanemod=types.ModuleType('local_lane_selection')
sys.modules['local_lane_selection']=_lanemod
exec(compile(__frxy_source__('client_lane_selection.py'),'client_lane_selection.py','exec'),_lanemod.__dict__)

_lanemod=types.ModuleType('local_battle_lanes')
sys.modules['local_battle_lanes']=_lanemod
exec(compile(__frxy_source__('client_battle_lanes.py'),'client_battle_lanes.py','exec'),_lanemod.__dict__)

_lanemod.enable()
