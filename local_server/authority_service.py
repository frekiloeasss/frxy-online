"""R40 authority account/room/battle HTTP and native gateway in one process."""
import argparse
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path
from flask import jsonify,request
from werkzeug.serving import make_server
from authority_app import create_authority_app
from native_runtime import NativeRuntimeFactory
from native_launcher import MuMuLauncher
from game_store import GameStore,HERO_IDS
from network_config import load_network
from battle_http import BattleRequestHandler
import gateway

ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=18765)
    args=parser.parse_args()
    network=load_network()
    data=ROOT/'data'
    data.mkdir(exist_ok=True)
    worker=ROOT/'runtime/script.native-worker.npk'
    manifest=json.loads(worker.with_suffix('.manifest.json').read_text('utf8'))
    if hashlib.sha256(worker.read_bytes()).hexdigest()!=manifest['sha256'] or manifest.get('public_updater_enabled') is not False:
        raise RuntimeError('Unverified private native worker')
    MuMuLauncher.info()
    store=GameStore(data/'accounts.sqlite3')
    launcher=MuMuLauncher(store,data/'authority-workers',worker,http_port=args.port,gateway_port=18766)
    factory=NativeRuntimeFactory(HERO_IDS,launcher.start,launcher.stop)
    app=create_authority_app(data/'accounts.sqlite3',network,factory,diagnostics_path=data/'network-diagnostics.sqlite3')
    service=app.extensions['server_authority']
    operator=secrets.token_urlsafe(32)
    (data/'authority-operator.private').write_text(operator,encoding='ascii')
    def state():
        with service.lock:
            sessions={mid:dict(peers={str(uid):dict(peer) for uid,peer in session['peers'].items()},
                received=dict(session['received']),acked=dict(session['acked']),event_acks=dict(session['event_acks']),
                event_seq=session['event_seq'],event_queue=len(session['events']),pending_inputs=len(session['pending']),
                tick=(session['snapshot'] or {}).get('tick'),error=session['error'],completed=session['completed'],
                outcome=dict(seq=session['outcome']['seq'],winner=session['outcome']['data']['winner']) if session['outcome'] else None)
                for mid,session in service.sessions.items()}
        with factory.lock:
            workers={mid:runtime.status() for mid,runtime in factory.runtimes.items()}
        return dict(version='R40',authority='server-authority-v1',p2p_enabled=False,
            sessions=sessions,workers=workers,timestamp=time.time())
    @app.get('/integration/state')
    def operator_state():
        if not hmac.compare_digest(request.headers.get('Authorization',''),'Bearer '+operator):
            return jsonify(error='operator authorization required'),403
        return jsonify(state())
    old_health=app.view_functions['health']
    def health():
        result=old_health().get_json()
        result.update(authority='server-authority-v1',release='R40',p2p_enabled=False,max_humans=2,required_ai=8)
        return jsonify(result)
    app.view_functions['health']=health
    def servers():
        identity=app.make_response(app.view_functions['me']())
        if identity.status_code!=200:
            return identity
        return jsonify(servers=[dict(id=1,name='服务器战斗大厅',host=network['advertised_host'],port=18766)],
            capabilities=['account_binding','hero_assets','lobby','server_authority'],battle_available=True,max_humans=2,required_ai=8)
    app.view_functions['servers']=servers
    class Handler(gateway.GatewayHandler):
        def handle(self):
            try:
                gateway.serve(self.request,self.server.entity_type,store=store)
            except (ValueError,EOFError,OSError,gateway.DecodeError):
                pass
    gateway.GatewayServer.allow_reuse_address=True
    addresses=list(dict.fromkeys([network['bind'],'127.0.0.1']))
    listeners=[]
    try:
        for address in addresses:
            http=make_server(address,args.port,app,threaded=True,request_handler=BattleRequestHandler)
            listeners.append(http)
            native=gateway.GatewayServer((address,18766))
            native.RequestHandlerClass=Handler
            listeners.append(native)
        service.start()
        for listener in listeners:
            threading.Thread(target=listener.serve_forever,daemon=True).start()
        (data/'server.pid').write_text(str(os.getpid()),encoding='ascii')
        (data/'gateway.pid').write_text(str(os.getpid()),encoding='ascii')
        print('R40 authority service ready: '+','.join(addresses),flush=True)
        while True:
            temporary=data/'authority-state.tmp'
            temporary.write_text(json.dumps(state(),indent=2),encoding='utf8')
            temporary.replace(data/'authority-state.json')
            time.sleep(1)
    finally:
        service.close()
        app.extensions['network_diagnostics'].close()
        for listener in listeners:
            listener.server_close()

if __name__=='__main__':
    main()
