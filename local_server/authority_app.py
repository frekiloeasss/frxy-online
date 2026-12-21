"""Opt-in authority application; refuses gameplay without a real runtime.

Not the deployed legacy relay. Use only after supplying and verifying a
server-owned NeoX EngineRuntime factory. P2P is disabled in both applications.
"""
from flask import jsonify, request, g
import re
from server import create_app
from rooms import RoomError
from battle_sync import SyncError
from server_authority import ServerAuthority, RuntimeUnavailable, ADAPTER
from native_runtime import WorkerAuthenticationError

def create_authority_app(db_path=None, network=None, runtime_factory=None, diagnostics_path=None):
    app=create_app(db_path,network)
    rooms=app.extensions['local_rooms']
    service=ServerAuthority(rooms,runtime_factory)
    app.extensions['server_authority']=service
    original_begin=rooms._begin_match
    def begin(room,players):
        original_begin(room,players)
        room['match'].update(authority=ADAPTER,transport='server')
    rooms._begin_match=begin

    def exchange():
        if request.headers.get('Authorization'):
            handler=getattr(runtime_factory,'worker_exchange',None)
            if handler is None:
                return jsonify(error='trusted worker not configured'),403
            try:
                return jsonify(handler(request.get_json(),request.headers['Authorization']))
            except WorkerAuthenticationError:
                return jsonify(error='trusted worker credential required'),403
            except SyncError as exc:
                return jsonify(error=str(exc)),409
        identity=app.make_response(app.view_functions['me']())
        if identity.status_code!=200:
            return identity
        g.network_uid=identity.get_json()['id']
        mid=request.get_json().get('match_id')
        g.network_match=mid if isinstance(mid,str) and re.fullmatch('[0-9a-f]{32}',mid) else None
        try:
            return jsonify(service.exchange(identity.get_json()['id'],request.get_json()))
        except RuntimeUnavailable as exc:
            return jsonify(error=str(exc),retryable=True),503
        except (RoomError,SyncError) as exc:
            return jsonify(error=str(exc)),409
    app.view_functions['battle_exchange']=exchange

    @app.get('/api/battle/capabilities')
    def capabilities():
        return jsonify(authority=ADAPTER,p2p_enabled=False,
                       runtime_factory_configured=runtime_factory is not None,
                       legacy_host_fallback=False)
    if diagnostics_path is not None:
        from network_diagnostics import register_network_diagnostics
        register_network_diagnostics(app,diagnostics_path,rooms)
    return app
