"""Native runtime lifecycle confined to the dedicated, identity-checked VM 4."""
import os
import hashlib
import json
import secrets
import subprocess
import threading
import time
from pathlib import Path

MANAGER=Path(os.environ.get('FRXY_MUMU_MANAGER','MuMuManager.exe'))
ADB=Path(os.environ.get('FRXY_ADB','adb.exe'))
DOCS='/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents'

class MuMuLauncher:
    def __init__(self,store,root,worker_overlay,http_port=19875,gateway_port=19876):
        self.store=store
        self.root=Path(root)
        self.overlay=Path(worker_overlay)
        self.lock=threading.Lock()
        self.sessions={}
        self.current_match=None
        self.serial=None
        self.http_port,self.gateway_port=http_port,gateway_port
    @staticmethod
    def info():
        raw=subprocess.check_output([str(MANAGER),'info','-v','4'],timeout=15)
        info=json.loads(raw)
        if info.get('name')!='FRXY-ServerRuntime' or info.get('created_timestamp')!=int(os.environ['FRXY_WORKER_CREATED_TIMESTAMP']):
            raise RuntimeError('Dedicated VM identity mismatch')
        return info
    def adb(self,*args):
        if self.serial is None:
            raise RuntimeError('Dedicated VM ADB endpoint not ready')
        for attempt in range(6):
            try:
                return subprocess.check_output([str(ADB),'-s',self.serial,*map(str,args)],stderr=subprocess.STDOUT,timeout=90)
            except subprocess.CalledProcessError:
                if args[0]!='push' or attempt==5:
                    raise
                time.sleep(2)
    def start(self,runtime):
        with self.lock:
            if runtime.closed:
                return
            self.current_match=runtime.match['id']
            info=self.info()
            if not info.get('is_process_started'):
                subprocess.run([str(MANAGER),'control','-v','4','launch'],check=True,capture_output=True,timeout=30)
            deadline=time.monotonic()+90
            while True:
                info=self.info()
                if info.get('is_android_started'):
                    self.serial=info['adb_host_ip']+':'+str(info['adb_port'])
                    subprocess.run([str(ADB),'connect',self.serial],capture_output=True,timeout=10)
                    check=subprocess.run([str(ADB),'-s',self.serial,'get-state'],capture_output=True,timeout=5)
                    boot=subprocess.run([str(ADB),'-s',self.serial,'shell','getprop','sys.boot_completed'],capture_output=True,timeout=10)
                    storage=subprocess.run([str(ADB),'-s',self.serial,'shell','test','-w',DOCS],capture_output=True,timeout=10)
                    if check.returncode==0 and check.stdout.strip()==b'device' and boot.returncode==0 and boot.stdout.strip()==b'1' and storage.returncode==0:
                        break
                if runtime.closed:
                    return
                if time.monotonic()>deadline:
                    raise RuntimeError('Dedicated VM boot timeout')
                time.sleep(1)
            subprocess.run([str(MANAGER),'control','-v','4','hide_window'],capture_output=True,timeout=15)
            self.adb('shell','am','force-stop','com.netease.frxy')
            if runtime.closed:
                return
            folder=self.root/runtime.match['id']
            folder.mkdir(parents=True,exist_ok=True)
            (folder/'device.json').write_text(json.dumps(dict(vm=4,serial=self.serial,created=info['created_timestamp'])),encoding='utf8')
            local=runtime.match['humans'][0]
            uid=local['user_id']
            token=secrets.token_urlsafe(32)
            digest=hashlib.sha256(token.encode()).hexdigest()
            with self.store.connect() as db:
                db.execute('INSERT INTO sessions(digest,user_id,expires) VALUES(?,?,?)',(digest,uid,int(time.time())+3600))
            self.sessions[runtime.match['id']]=digest
            ticket=self.store.issue_ticket(uid,token)
            config=dict(url='http://127.0.0.1:18765',session=token,user_id=uid,host=uid,
                match_id=runtime.match['id'],lineup=runtime.match['lineup'],world_sync=True,
                server_worker=True,worker_token=runtime.token,seed=runtime.match['seed'],
                loadout_sync=runtime.match.get('loadout_sync',False),
                loadout_revision=runtime.match.get('loadout_revision',1))
            files={'server_worker_config.json':json.dumps(config),'local_game_ticket':ticket,
                'server_connection.json':json.dumps({'server_ip':'127.0.0.1'}),
                'super_solenoid_engine':'INCEPTION_SKIP_PATCH'}
            for name,value in files.items():
                path=folder/name
                path.write_text(value,encoding='utf8')
                self.adb('push',path,DOCS+'/'+name)
            self.adb('push',self.overlay,DOCS+'/script.npk')
            actual=self.adb('shell','sha256sum',DOCS+'/script.npk').decode().split()[0]
            if actual!=hashlib.sha256(self.overlay.read_bytes()).hexdigest():
                raise RuntimeError('Worker overlay hash mismatch')
            self.adb('shell','touch',DOCS+'/local_login_enabled',DOCS+'/local_entity_test')
            self.adb('reverse','tcp:18765','tcp:'+str(self.http_port))
            self.adb('reverse','tcp:18766','tcp:'+str(self.gateway_port))
            if not runtime.closed:
                self.adb('shell','monkey','-p','com.netease.frxy','1')
    def stop(self,runtime):
        with self.lock:
            info=self.info()
            try:
                if self.current_match==runtime.match['id'] and info.get('is_android_started'):
                    self.serial=info['adb_host_ip']+':'+str(info['adb_port'])
                    self.adb('shell','am','force-stop','com.netease.frxy')
                    self.current_match=None
            finally:
                digest=self.sessions.pop(runtime.match['id'],None)
                if digest:
                    with self.store.connect() as db:
                        db.execute('DELETE FROM sessions WHERE digest=?',(digest,))
