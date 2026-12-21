"""Bounded, authenticated diagnostics; never a battle authority input."""
import csv
import datetime
import ipaddress
import json
import math
import queue
import re
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from pathlib import Path
from flask import g,jsonify,request
from rooms import RoomError

MAC=re.compile(r'[0-9a-f]{2}(?::[0-9a-f]{2}){5}\Z')

def number(value,maximum=10**15):
    if value is None:
        return None
    if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=maximum:
        raise ValueError('invalid numeric diagnostic')
    return value

def address(value):
    if value is None:
        return None
    return str(ipaddress.ip_address(value))

def endpoint(value):
    if value is None:
        return None
    if not isinstance(value,list) or len(value)!=2 or type(value[1]) is not int or not 0<=value[1]<=65535:
        raise ValueError('invalid socket endpoint')
    return [address(value[0]),value[1]]

def validate(body):
    if not isinstance(body,dict) or set(body)!={'schema','match_id','client_time','device','event','metrics'} or type(body['schema']) is not int or body['schema']!=1:
        raise ValueError('invalid diagnostic schema')
    if not isinstance(body['match_id'],str) or not re.fullmatch('[0-9a-f]{32}',body['match_id']):
        raise ValueError('invalid match')
    if body['event'] not in ('sample','transport_error','closed'):
        raise ValueError('invalid diagnostic event')
    device=body['device']
    if not isinstance(device,dict) or set(device)!={'install_id','interfaces','mac_status'}:
        raise ValueError('invalid device data')
    install_id=str(uuid.UUID(device['install_id']))
    if device['mac_status'] not in ('available','restricted_or_unavailable'):
        raise ValueError('invalid MAC availability')
    rows=device['interfaces']
    if not isinstance(rows,list) or len(rows)>16:
        raise ValueError('interface limit')
    interfaces=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)-{'name','mac','mac_status','ipv4','locally_administered'}:
            raise ValueError('invalid interface')
        if not isinstance(row.get('name'),str) or not re.fullmatch('[A-Za-z0-9_.-]{1,32}',row['name']):
            raise ValueError('invalid interface name')
        mac=row.get('mac')
        status=row.get('mac_status')
        if status not in ('current_interface_address','restricted_or_unavailable','placeholder_or_invalid'):
            raise ValueError('invalid MAC status')
        if mac is not None:
            if not isinstance(mac,str) or not MAC.fullmatch(mac) or mac in ('00:00:00:00:00:00','02:00:00:00:00:00','ff:ff:ff:ff:ff:ff') or int(mac[:2],16)&1:
                raise ValueError('invalid or placeholder MAC')
        if (mac is not None)!=(status=='current_interface_address'):
            raise ValueError('MAC status mismatch')
        interfaces.append(dict(name=row['name'],mac=mac,mac_status=status,ipv4=address(row.get('ipv4')),
            locally_administered=bool(int(mac[:2],16)&2) if mac else None))
    if (device['mac_status']=='available')!=any(row['mac'] for row in interfaces):
        raise ValueError('device MAC availability mismatch')
    metrics=body['metrics']
    allowed={'rtt_ms','server_ms','exchanges','failures','error_type','http_status','connections','local','peer','applied_tick','server_tick','acked_input','pending_commands',
        'last_error_type','last_error_time','last_error_http_status','battle_status','battle_error'}
    if not isinstance(metrics,dict) or set(metrics)!=allowed:
        raise ValueError('invalid diagnostic metrics')
    clean={}
    for key in ('rtt_ms','server_ms'):
        values=metrics[key]
        if not isinstance(values,dict) or set(values)!={'last','minimum','average','p95','maximum','jitter','count'}:
            raise ValueError('invalid RTT window')
        clean[key]={name:number(value,128 if name=='count' else 120000) for name,value in values.items()}
    for key in ('exchanges','failures','connections','applied_tick','pending_commands'):
        if type(metrics[key]) is not int:
            raise ValueError('invalid counter')
        clean[key]=number(metrics[key])
    for key in ('server_tick','acked_input','last_error_time'):
        clean[key]=number(metrics[key])
    error=metrics['error_type']
    if error is not None and (not isinstance(error,str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,63}',error)):
        raise ValueError('invalid error class')
    status=metrics['http_status']
    if status is not None and (type(status) is not int or not 100<=status<=599):
        raise ValueError('invalid HTTP status')
    clean.update(error_type=error,http_status=status,local=endpoint(metrics['local']),peer=endpoint(metrics['peer']))
    last_error=metrics['last_error_type']
    if last_error is not None and (not isinstance(last_error,str) or not re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,63}',last_error)):
        raise ValueError('invalid previous error')
    last_status=metrics['last_error_http_status']
    if last_status is not None and (type(last_status) is not int or not 100<=last_status<=599):
        raise ValueError('invalid previous HTTP status')
    if metrics['battle_status'] not in (None,'active','paused','aborted','completed'):
        raise ValueError('invalid battle status')
    battle_error=metrics['battle_error']
    if battle_error is not None and (not isinstance(battle_error,str) or not re.fullmatch('[A-Z0-9_]{1,64}',battle_error)):
        raise ValueError('invalid battle error')
    clean.update(last_error_type=last_error,last_error_http_status=last_status,battle_status=metrics['battle_status'],battle_error=battle_error)
    return dict(schema=1,match_id=body['match_id'],client_time=number(body['client_time']),event=body['event'],
        device=dict(install_id=install_id,interfaces=interfaces,mac_status=device['mac_status']),metrics=clean)

class DiagnosticsStore:
    def __init__(self,path,retention_days=7):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript('''CREATE TABLE IF NOT EXISTS network_events (
              id INTEGER PRIMARY KEY, server_time REAL NOT NULL, user_id INTEGER,
              match_id TEXT, device_id TEXT, source_ip TEXT, source_port INTEGER,
              kind TEXT NOT NULL, details TEXT NOT NULL);
              CREATE INDEX IF NOT EXISTS network_time ON network_events(server_time);
              CREATE INDEX IF NOT EXISTS network_match ON network_events(match_id,user_id);''')
        self.retention_days=retention_days
        self.pending=queue.Queue(1024)
        self.stopping=threading.Event()
        self.dropped=0
        self.thread=threading.Thread(target=self.run,daemon=True,name='network-diagnostic-writer')
        self.thread.start()

    def record(self,uid,mid,device,source_ip,source_port,kind,details):
        if self.stopping.is_set():
            self.dropped+=1
            return False
        row=(time.time(),uid,mid,device,source_ip,source_port,kind,json.dumps(details,allow_nan=False,separators=(',',':')))
        try:
            self.pending.put_nowait(row)
            return True
        except queue.Full:
            self.dropped+=1
            return False

    def run(self):
        purge=0
        while not self.stopping.is_set() or not self.pending.empty():
            try:
                row=self.pending.get(timeout=.2)
            except queue.Empty:
                continue
            try:
                with closing(sqlite3.connect(self.path,timeout=1)) as db, db:
                    db.execute('INSERT INTO network_events(server_time,user_id,match_id,device_id,source_ip,source_port,kind,details) VALUES(?,?,?,?,?,?,?,?)',row)
                    if time.time()>purge:
                        db.execute('DELETE FROM network_events WHERE server_time<?',(time.time()-self.retention_days*86400,))
                        purge=time.time()+3600
            except (OSError,sqlite3.Error):
                self.dropped+=1
            finally:
                self.pending.task_done()

    def close(self):
        self.stopping.set()
        self.thread.join(3)

def register_network_diagnostics(app,path,rooms):
    store=DiagnosticsStore(path)
    app.extensions['network_diagnostics']=store
    last_reports={}
    last_requests={}
    lock=threading.Lock()
    def limited(mapping,key,interval):
        with lock:
            now=time.monotonic()
            previous=mapping.get(key)
            if previous is not None and now-previous<interval:
                return True
            if len(mapping)>=2048:
                mapping.pop(next(iter(mapping)))
            mapping[key]=now
            return False
    def source():
        try:
            return address(request.remote_addr),int(request.environ.get('REMOTE_PORT',0))
        except (ValueError,TypeError):
            return None,None

    @app.before_request
    def diagnostic_start():
        g.network_request_start=time.perf_counter()

    @app.after_request
    def diagnostic_finish(response):
        started=getattr(g,'network_request_start',None)
        duration=(time.perf_counter()-started)*1000 if started is not None else None
        path=request.path
        if path=='/api/battle/exchange' and duration is not None:
            response.headers['X-Battle-Server-Ms']='%.3f'%duration
        if path=='/api/network/diagnostics':
            return response
        tracked=path in ('/api/battle/exchange','/api/login','/api/game/ticket') or bool(re.fullmatch('/api/rooms/[a-z_]{1,24}',path))
        if tracked:
            ip,port=source()
            uid=getattr(g,'network_uid',None)
            if not limited(last_requests,(uid,ip,path,response.status_code),1 if response.status_code>=400 else 5):
                store.record(uid,getattr(g,'network_match',None),None,ip,port,'http_request',
                    dict(path=path,status=response.status_code,server_ms=duration,proxy_headers_ignored=bool(request.headers.get('X-Forwarded-For'))))
        return response

    @app.post('/api/network/diagnostics')
    def submit():
        identity=app.make_response(app.view_functions['me']())
        if identity.status_code!=200:
            return identity
        uid=identity.get_json()['id']
        try:
            body=validate(request.get_json())
            with rooms.lock:
                room=rooms._get(uid)
                match=room.get('match')
                if not match or match['id']!=body['match_id'] or uid not in {p['user_id'] for p in match['humans']}:
                    return jsonify(error='not a participant in this match'),409
            if limited(last_reports,uid,1):
                return jsonify(error='diagnostic report rate limit'),429
            ip,port=source()
            if not store.record(uid,body['match_id'],body['device']['install_id'],ip,port,'client_sample',body):
                return jsonify(error='diagnostic queue full'),503
            return jsonify(recorded=True),202
        except RoomError:
            return jsonify(error='not a participant in this match'),409
        except (ValueError,TypeError,KeyError,AttributeError) as error:
            return jsonify(error='invalid diagnostic report'),400

    return store

def export(path,destination,match_id=None,source_ip=None):
    if not Path(path).is_file():
        raise FileNotFoundError('diagnostic database is not available yet')
    clauses=[]
    args=[]
    if match_id:
        clauses.append('match_id=?');args.append(match_id)
    if source_ip:
        clauses.append('source_ip=?');args.append(address(source_ip))
    query='SELECT * FROM network_events'+(' WHERE '+' AND '.join(clauses) if clauses else '')+' ORDER BY server_time,id'
    columns=['server_time_utc','user_id','match_id','device_id','source_ip_observed','source_port_observed','kind',
        'local_ip_reported','peer_ip_reported','interface_ipv4_reported','mac_reported','mac_status','rtt_last_ms','rtt_avg_ms','rtt_p95_ms','rtt_max_ms',
        'jitter_ms','server_duration_avg_ms','http_exchanges','http_failures','http_failure_ratio','connections','error_type','http_status',
        'last_error_type','last_error_client_time','battle_status','battle_error','request_path']
    count=0
    with closing(sqlite3.connect(path)) as db,Path(destination).open('w',encoding='utf-8-sig',newline='') as stream:
        db.row_factory=sqlite3.Row
        writer=csv.DictWriter(stream,columns)
        writer.writeheader()
        for row in db.execute(query,args):
            details=json.loads(row['details'])
            metrics=details.get('metrics',{})
            device=details.get('device',{})
            rtt=metrics.get('rtt_ms',{})
            total=metrics.get('exchanges',0)+metrics.get('failures',0)
            writer.writerow(dict(server_time_utc=datetime.datetime.fromtimestamp(row['server_time'],datetime.timezone.utc).isoformat(),
                user_id=row['user_id'],match_id=row['match_id'],device_id=row['device_id'],source_ip_observed=row['source_ip'],
                source_port_observed=row['source_port'],kind=row['kind'],local_ip_reported=(metrics.get('local') or [''])[0],
                peer_ip_reported=(metrics.get('peer') or [''])[0],mac_reported=';'.join(i['mac'] for i in device.get('interfaces',[]) if i['mac']),
                interface_ipv4_reported=';'.join(i['name']+'='+i['ipv4'] for i in device.get('interfaces',[]) if i['ipv4']),
                mac_status=device.get('mac_status',''),rtt_last_ms=rtt.get('last'),rtt_avg_ms=rtt.get('average'),rtt_p95_ms=rtt.get('p95'),
                rtt_max_ms=rtt.get('maximum'),jitter_ms=rtt.get('jitter'),server_duration_avg_ms=metrics.get('server_ms',{}).get('average',details.get('server_ms')),
                http_exchanges=metrics.get('exchanges'),http_failures=metrics.get('failures'),
                http_failure_ratio=metrics.get('failures',0)/total if total else None,connections=metrics.get('connections'),
                error_type=metrics.get('error_type'),http_status=metrics.get('http_status',details.get('status')),
                last_error_type=metrics.get('last_error_type'),last_error_client_time=metrics.get('last_error_time'),
                battle_status=metrics.get('battle_status'),battle_error=metrics.get('battle_error'),request_path=details.get('path')))
            count+=1
    return count

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--db',type=Path,required=True)
    parser.add_argument('--csv',type=Path,required=True)
    parser.add_argument('--match')
    parser.add_argument('--ip')
    args=parser.parse_args()
    print(json.dumps(dict(rows=export(args.db,args.csv,args.match,args.ip),csv=str(args.csv))))
