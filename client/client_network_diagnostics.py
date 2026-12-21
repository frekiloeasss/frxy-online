# coding: utf-8
"""Best-effort app-permission network diagnostics; no engine or root access."""
import collections
import json
import math
import os
import re
import socket
import struct
import threading
import time
import uuid

DOCS='/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents'
MAC=re.compile(r'^[0-9a-f]{2}(:[0-9a-f]{2}){5}$')

def identity(docs=DOCS):
    path=os.path.join(docs,'network_install_id.txt')
    try:
        with open(path,'r') as stream:
            install_id=str(uuid.UUID(stream.read(64).strip()))
    except (IOError,ValueError):
        install_id=str(uuid.uuid4())
        with open(path,'w') as stream:
            stream.write(install_id)
    interfaces=[]
    try:
        names=sorted(os.listdir('/sys/class/net'))
    except OSError:
        names=[]
    for name in names[:16]:
        if name=='lo' or not re.match(r'^[A-Za-z0-9_.-]{1,32}$',name):
            continue
        row=dict(name=name,mac=None,mac_status='restricted_or_unavailable',ipv4=None)
        try:
            with open('/sys/class/net/'+name+'/address','r') as stream:
                value=stream.read(64).strip().lower()
            if MAC.match(value) and value not in ('00:00:00:00:00:00','02:00:00:00:00:00','ff:ff:ff:ff:ff:ff') and not (int(value[:2],16)&1):
                row.update(mac=value,mac_status='current_interface_address',locally_administered=bool(int(value[:2],16)&2))
            else:
                row['mac_status']='placeholder_or_invalid'
        except (IOError,OSError):
            pass
        try:
            import fcntl
            handle=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            try:
                result=fcntl.ioctl(handle.fileno(),0x8915,struct.pack('256s',name.encode('ascii')[:15]))
                row['ipv4']=socket.inet_ntoa(result[20:24])
            finally:
                handle.close()
        except (ImportError,IOError,OSError):
            pass
        interfaces.append(row)
    return dict(install_id=install_id,interfaces=interfaces,
        mac_status='available' if any(row['mac'] for row in interfaces) else 'restricted_or_unavailable')

def distribution(samples):
    if not samples:
        return dict(last=None,minimum=None,average=None,p95=None,maximum=None,jitter=None,count=0)
    values=sorted(samples)
    return dict(last=samples[-1],minimum=values[0],average=sum(samples)/len(samples),
        p95=values[max(0,int(math.ceil(len(values)*.95))-1)],maximum=values[-1],
        jitter=sum(abs(b-a) for a,b in zip(samples,samples[1:]))/max(1,len(samples)-1),count=len(samples))

class Reporter(object):
    """One bounded sample, separate I/O thread, five-second report cadence."""
    def __init__(self,config,docs=DOCS,interval=5):
        self.config={key:config[key] for key in ('url','session','match_id')}
        self.docs,self.interval=docs,interval
        self.lock=threading.Lock()
        self.wake=threading.Event()
        self.stopping=threading.Event()
        self.rtts=collections.deque(maxlen=128)
        self.server_times=collections.deque(maxlen=128)
        self.exchanges=self.failures=0
        self.latest={}
        self.last_error_type=self.last_error_time=self.last_error_http_status=None
        self.next_emit=0
        self.thread=threading.Thread(target=self.run)
        self.thread.daemon=True
        self.thread.start()

    def observe(self,rtt=None,error=None,transport=None,payload=None,result=None):
        with self.lock:
            if error:
                self.failures+=1
                self.last_error_type=error
                self.last_error_time=time.time()
                self.last_error_http_status=getattr(transport,'last_http_status',None)
            else:
                self.exchanges+=1
                self.rtts.append(float(rtt))
            server_time=getattr(transport,'server_duration_ms',None)
            if not error and server_time is not None:
                self.server_times.append(server_time)
            self.latest=dict(error_type=error,http_status=getattr(transport,'last_http_status',None),
                connections=getattr(transport,'connections',0),
                local=getattr(transport,'local_endpoint',None),peer=getattr(transport,'peer_endpoint',None),
                applied_tick=(payload or {}).get('snapshot_tick',0),server_tick=(result or {}).get('server_tick'),
                acked_input=(result or {}).get('acked_input'),pending_commands=len((payload or {}).get('commands',[])),
                last_error_type=self.last_error_type,last_error_time=self.last_error_time,last_error_http_status=self.last_error_http_status,
                battle_status=(result or {}).get('status'),battle_error=(result or {}).get('error'))
        self.wake.set()

    def snapshot(self,device):
        with self.lock:
            latest=dict(self.latest)
            if not latest:
                return None
            return dict(schema=1,match_id=self.config['match_id'],client_time=time.time(),device=device,
                event='closed' if self.stopping.is_set() else ('transport_error' if latest['error_type'] else 'sample'),
                metrics=dict(rtt_ms=distribution(list(self.rtts)),server_ms=distribution(list(self.server_times)),
                    exchanges=self.exchanges,failures=self.failures,**latest))

    def run(self):
        try:
            device=identity(self.docs)
        except Exception:
            device=dict(install_id=str(uuid.uuid4()),interfaces=[],mac_status='restricted_or_unavailable')
        while True:
            self.wake.wait(.5)
            self.wake.clear()
            if time.time()>=self.next_emit or self.stopping.is_set():
                body=self.snapshot(device)
                if body is not None:
                    self.emit(body)
                    self.next_emit=time.time()+self.interval
            if self.stopping.is_set():
                return

    def emit(self,body):
        # Diagnostics failure cannot interrupt the transport or write secrets.
        try:
            path=os.path.join(self.docs,'network-diagnostics.jsonl')
            if os.path.exists(path) and os.path.getsize(path)>2*1024*1024:
                previous=path+'.previous'
                if os.path.exists(previous):
                    os.remove(previous)
                os.rename(path,previous)
            with open(path,'ab') as stream:
                stream.write((json.dumps(body,separators=(',',':'))+'\n').encode('utf8'))
        except Exception:
            pass
        connection=None
        try:
            try:
                from httplib import HTTPConnection
                from urlparse import urlsplit
            except ImportError:
                from http.client import HTTPConnection
                from urllib.parse import urlsplit
            endpoint=urlsplit(self.config['url'])
            if endpoint.scheme!='http' or not endpoint.hostname or endpoint.username or endpoint.password:
                return
            connection=HTTPConnection(endpoint.hostname,endpoint.port or 80,timeout=.5)
            raw=json.dumps(body,separators=(',',':')).encode('utf8')
            connection.request('POST','/api/network/diagnostics',raw,
                {'Content-Type':'application/json','Cookie':'local_session='+self.config['session']})
            response=connection.getresponse()
            response.read(4096)
        except Exception:
            pass
        finally:
            if connection is not None:
                connection.close()

    def close(self):
        self.stopping.set()
        self.wake.set()
        self.thread.join(1)
