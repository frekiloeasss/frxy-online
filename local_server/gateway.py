"""NeoX TCP test gateway with local account tickets.

Plain TCP mode is selected explicitly by the local diagnostic client. Production
session encryption is not implemented. Lobby replies describe an empty local world.
"""
import argparse
import json
from pathlib import Path
import socket
import struct
import hashlib
import time
import threading
import socketserver
from bson import BSON
from google.protobuf import descriptor_pool, message_factory
from google.protobuf.message import DecodeError
from game_store import GameStore
from network_config import load_network

ROOT = Path(__file__).resolve().parents[1]
POOL = descriptor_pool.DescriptorPool()
for name in ('common.proto', 'client_gate.proto'):
    POOL.AddSerializedFile((ROOT/'local_server/protocol'/(name+'.pb')).read_bytes())


def message(name, **values):
    return message_factory.GetMessageClass(POOL.FindMessageTypeByName('mobile.server.'+name))(**values)


def frame(index, msg):
    payload = msg.SerializeToString()
    return struct.pack('<IH', len(payload)+2, index)+payload


def read_exact(conn, count):
    result = bytearray()
    while len(result)<count:
        chunk = conn.recv(count-len(result))
        if not chunk:
            raise EOFError('connection ended')
        result.extend(chunk)
    return bytes(result)


def read_frame(conn):
    size = struct.unpack('<I',read_exact(conn,4))[0]
    if not 2<=size<=1024*1024:
        raise ValueError('invalid frame size')
    body=read_exact(conn,size)
    return struct.unpack('<H',body[:2])[0],body[2:]


def unpack_batch(index, payload):
    if index != 32768:
        yield index, payload
        return
    while payload:
        if len(payload) < 6:
            raise ValueError('truncated batch header')
        size, inner = struct.unpack_from('<IH', payload)
        if not 2 <= size <= 1024*1024 or size+4 > len(payload) or inner == 32768:
            raise ValueError('invalid batch member')
        yield inner, payload[6:4+size]
        payload = payload[4+size:]


def rpc_index(name):
    return int.from_bytes(hashlib.md5((name+'0').encode()).digest()[-4:], 'big') & 0x7fffffff


# Callback names and argument shapes recovered from 4.3.100 client methods.
# No purchase, reward-claim, or battle success is fabricated.
REPLIES = {
    'request_daily_task_info': ('on_get_daily_task_info', [{'tasks': {}, 'cur_score': 0, 'week_cur_score': 0}]),
    'request_daily_reward_task_info': ('on_get_daily_reward_task_info', [{'tasks': {}}]),
    'request_activities_info': ('on_get_activities_info', [{}]),
    'request_activities_red_point_info': ('on_request_activities_red_point_info', [{}]),
    'get_weekly_report': ('on_get_weekly_report', [{}]),
    'query_update_notice_info': ('reply_query_update_notice_info', [{}]),
    'sms_query': ('on_sms_query', [{}]),
    'query_club_apply_and_invite': ('on_query_club_apply_and_invite', [[], []]),
    'query_firstpay_reward_status': ('on_query_firstpay_reward_status', [{}]),
    'pull_gift_messages': ('on_pull_gift_messages', [{}]),
    'query_all_contest_state_records': ('on_query_all_contest_state_records', [{}]),
    'query_all_custom_equip_lists': ('on_get_all_custom_equip_list', [{}]),
    'check_follow_feed_red': ('on_check_follow_feed_red', [False]),
    'query_camp_battle_info': ('on_query_camp_battle_info', [{}]),
}
RPC_NAMES = {rpc_index(name): name for name in [*REPLIES, 'sync_time', 'set_favor_hero_list', 'local_select_hero', 'put_on_dress', 'take_off_dress']}


def skin_reply(request, store, user_id, name):
    if request.id != ('avtr%012d'%user_id).encode():
        raise ValueError('skin RPC requires authenticated avatar')
    try:
        if request.param.HasField('value') or not request.param.HasField('dict'):
            raise ValueError('invalid skin arguments')
        items = request.param.dict.item
        if len(items) != 5:
            raise ValueError('invalid skin argument count')
        args = []
        for index, item in enumerate(items):
            field = 'ivalue' if index < 4 else 'svalue'
            if item.HasField('dict') or not item.HasField('value') or not item.value.HasField(field):
                raise ValueError('invalid skin argument type')
            if len(item.value.ListFields()) != 1:
                raise ValueError('ambiguous skin argument')
            args.append(getattr(item.value,field))
        hero, context_fashion, dress_type, selected, text = args
        if dress_type != 0 or text != b'':
            raise ValueError('当前只接入已验证的皮肤穿戴')
        fashion = selected if name == 'put_on_dress' else 0
        store.select_skin(user_id,hero,fashion)
        result = {'ok':True,'hero_id':hero,'fashion_id':fashion,'context_fashion':context_fashion,
                  'source':name,'properties':store.skin_properties(user_id)}
    except ValueError as exc:
        result = {'ok':False,'error':str(exc)}
    reply = message('EntityMessage',id=request.id,parameters=BSON.encode({'__args':[result]}))
    reply.method.md5 = b'local_skins_sync'
    reply.method.index = -1
    return frame(5,reply)


def asset_reply(request, store, user_id):
    name = RPC_NAMES.get(request.method.index)
    if name in ('put_on_dress','take_off_dress'):
        return skin_reply(request,store,user_id,name)
    if name not in ('set_favor_hero_list', 'local_select_hero'):
        return None
    if request.id != ('avtr%012d'%user_id).encode():
        raise ValueError('asset RPC requires avatar')
    try:
        def integers(item, depth=0):
            if depth > 2:
                raise ValueError('invalid asset nesting')
            if item.HasField('dict') and not item.HasField('value'):
                if len(item.dict.item)>5:
                    raise ValueError('too many asset arguments')
                return [integers(child,depth+1) for child in item.dict.item]
            if item.HasField('value') and item.value.HasField('ivalue') and not item.HasField('dict'):
                return item.value.ivalue
            raise ValueError('asset arguments must be integer lists')
        args = integers(request.param)
        if not isinstance(args, list) or len(args) != 1:
            raise ValueError('invalid asset arguments')
        role = (store.save_favorites(user_id,args[0]) if name == 'set_favor_hero_list'
                else store.select_hero(user_id,args[0]))
        result = {'ok':True, 'favorites':role['favorites'], 'display_hero':role['display_hero'], 'source':name}
    except ValueError as exc:
        result = {'ok':False, 'error':str(exc)}
    reply = message('EntityMessage', id=request.id, parameters=BSON.encode({'__args':[result]}))
    reply.method.md5 = b'local_assets_sync'
    reply.method.index = -1
    return frame(5, reply)


def lobby_reply(index, payload):
    if index != 9:
        return None, None
    request = message('AreaMessage')
    request.ParseFromString(payload)
    if not request.IsInitialized():
        raise ValueError('incomplete AreaMessage')
    name = RPC_NAMES.get(request.method.index)
    if name == 'sync_time':
        now = time.time()
        # GameTime.get_time uses gmtime; ori_time adds the seconds-west offset.
        callback, args = 'sync_time', [now, now+28800.0, -28800.0]
    elif name in REPLIES:
        callback, args = REPLIES[name]
    else:
        return request.method.index, None
    reply = message('EntityMessage', id=request.id, parameters=BSON.encode({'__args': args}))
    reply.method.md5 = callback.encode('ascii')
    reply.method.index = -1
    return name, frame(5, reply)


def serve(conn, entity_type, store=None):
    store = store or GameStore()
    conn.settimeout(120)
    index,payload=read_frame(conn)
    if index!=2:
        raise ValueError('This development endpoint requires the explicit local plaintext test mode')
    request=message('ConnectServerRequest')
    request.ParseFromString(payload)
    if not request.IsInitialized() or request.type!=0:
        raise ValueError('invalid new connection request')
    identity=store.consume_ticket(request.clientid)
    user_id=identity['user_id']
    properties=store.properties(user_id)
    print('Authenticated local role '+str(properties['num_id']),flush=True)
    conn.sendall(frame(2,message('ConnectServerReply',type=1)))
    print('connect_reply sent; clientid_length='+str(len(request.clientid)),flush=True)
    for number,name in enumerate(['Account','PlayerAvatar'] if entity_type=='both' else [entity_type]):
        entity_id=(('avtr' if name=='PlayerAvatar' else 'acct')+'%012d'%user_id).encode('ascii')
        entity=message('EntityInfo',id=entity_id, info=BSON.encode(properties if name=='PlayerAvatar' else {}))
        entity.type.md5=name.encode('ascii')
        entity.type.index=-1
        conn.sendall(frame(3,entity))
        print('create_entity sent: '+name,flush=True)
    try:
        store.presence(identity)
        output=ROOT/'artifacts/gateway-capture/lobby-frames.jsonl'
        output.parent.mkdir(parents=True,exist_ok=True)
        while True:
            index,payload=read_frame(conn)
            if not store.session_valid(identity):
                raise ValueError('local account logged out')
            store.presence(identity)
            with output.open('a',encoding='utf-8') as stream:
                stream.write(json.dumps({'received_index':index,'bytes':len(payload),'hex':payload.hex()})+'\n')
            print(json.dumps({'received_index':index,'bytes':len(payload)}),flush=True)
            for inner, body in unpack_batch(index, payload):
                if inner==9:
                    req=message('AreaMessage');req.ParseFromString(body)
                    if req.id not in [('acct%012d'%user_id).encode(),('avtr%012d'%user_id).encode()]:
                        raise ValueError('foreign entity id')
                reply = asset_reply(req,store,user_id) if inner == 9 else None
                if reply:
                    name = RPC_NAMES.get(req.method.index)
                else:
                    name, reply = lobby_reply(inner, body)
                if reply:
                    conn.sendall(reply)
                print(json.dumps({'rpc': name, 'replied': bool(reply)}), flush=True)
    except (EOFError,socket.timeout):
        print('development connection ended',flush=True)
    finally:
        store.presence(identity,False)


class GatewayServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    daemon_threads = True
    request_queue_size = 16
    def __init__(self, address, entity_type='both'):
        self.entity_type = entity_type
        self.slots = threading.BoundedSemaphore(16)
        super().__init__(address, GatewayHandler)

    def process_request(self, request, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


class GatewayHandler(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            serve(self.request, self.server.entity_type)
        except (ValueError, EOFError, OSError, DecodeError) as exc:
            print('connection rejected: '+str(exc),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--entity',default='both',choices=['Account','PlayerAvatar','both'])
    parser.add_argument('--once', action='store_true', help='Exit after one diagnostic connection')
    args=parser.parse_args()
    network = load_network()
    with GatewayServer((network['bind'],18766), args.entity) as listener:
        if network['bind'] != '127.0.0.1' and not args.once:
            local_listener = GatewayServer(('127.0.0.1',18766), args.entity)
            threading.Thread(target=local_listener.serve_forever, daemon=True).start()
        print('Game gateway '+network['bind']+':18766',flush=True)
        if args.once:
            # Diagnostic mode waits for this one session before exiting.
            conn, address = listener.get_request()
            with conn:
                GatewayHandler(conn, address, listener)
        else:
            listener.serve_forever()
