"""Fixed MuMu-1 background launch, with an ephemeral admission ticket."""
from pathlib import Path
import os
import subprocess
import tempfile
import threading

ADB = os.environ.get('FRXY_ADB','adb.exe')
SERIAL = '127.0.0.1:16416'
DOCS = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents'
LOCK = threading.Lock()


def launch(ticket):
    if not LOCK.acquire(False):
        raise RuntimeError('Another launch is in progress')
    temp_path = None
    def adb(*args):
        subprocess.run([ADB,'-s',SERIAL,*args],check=True,capture_output=True,timeout=15)
    try:
        # Ticket is never a command-line argument or a log entry.
        with tempfile.NamedTemporaryFile(mode='w',delete=False,encoding='ascii') as stream:
            temp_path=Path(stream.name)
            stream.write(ticket)
        adb('reverse','tcp:18766','tcp:18766')
        adb('reverse','tcp:18765','tcp:18765')
        adb('push',str(temp_path),DOCS+'/local_game_ticket')
        adb('shell','touch',DOCS+'/local_login_enabled')
        adb('shell','touch',DOCS+'/local_entity_test')
        adb('shell','am','force-stop','com.netease.frxy')
        adb('shell','am','start','-n','com.netease.frxy/com.netease.ntunisdk.external.protocol.ProtocolLauncher')
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
        LOCK.release()
