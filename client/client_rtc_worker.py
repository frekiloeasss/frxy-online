"""Python 2.7-compatible private pipe interface to the packaged native worker."""
import os
import select
import struct
import subprocess
import threading
import time


class Worker(object):
    def __init__(self, command):
        raise RuntimeError('P2P_DISABLED')
        with open(os.devnull, 'wb') as errors:
            self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=errors, bufsize=0)
        self.lock = threading.RLock()

    def read(self, size, deadline):
        parts = []
        while size:
            wait = deadline - time.time()
            if wait <= 0 or not select.select([self.process.stdout], [], [], wait)[0]:
                raise IOError('RTC worker response timeout')
            part = os.read(self.process.stdout.fileno(), size)
            if not part:
                raise IOError('RTC worker stopped')
            parts.append(part)
            size -= len(part)
        return b''.join(parts)

    def rpc(self, message):
        with self.lock:
            deadline = time.time() + 3
            data = struct.pack('!I', len(message)) + message
            while data:
                wait = deadline - time.time()
                if wait <= 0 or not select.select([], [self.process.stdin], [], wait)[1]:
                    raise IOError('RTC worker request timeout')
                sent = os.write(self.process.stdin.fileno(), data[:8192])
                if sent <= 0:
                    raise IOError('RTC worker pipe closed')
                data = data[sent:]
            length = struct.unpack('!I', self.read(4, deadline))[0]
            if not 4 <= length <= 524293:
                raise IOError('invalid RTC worker reply')
            reply = self.read(length, deadline)
            return struct.unpack('!i', reply[:4])[0], reply[4:]

    def close(self):
        # Closing stdin asks the worker to dispose ICE, SCTP and DTLS and exit.
        try:
            self.process.stdin.close()
        except Exception:
            pass
        try:
            self.process.terminate()
        except Exception:
            pass
        try:
            self.process.stdout.close()
        except Exception:
            pass
        thread = threading.Thread(target=self.process.wait)
        thread.daemon = True
        thread.start()


def native_path():
    for line in open('/proc/self/maps'):
        if '/lib/' in line and 'libclient.so' in line:
            directory = os.path.dirname(line.strip().split()[-1])
            return os.path.join(directory, 'libfrxy_rtc_worker.so')
    raise IOError('game native library directory unavailable')
