"""Bounded HTTP keep-alive for battle exchange, on the existing account port."""
import io
import socket
import threading
from urllib.parse import urlsplit

from werkzeug.serving import WSGIRequestHandler
from werkzeug.wrappers import Response


class BattleRequestHandler(WSGIRequestHandler):
    protocol_version = 'HTTP/1.1'
    battle_slots = threading.BoundedSemaphore(32)

    def setup(self):
        super().setup()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.connection.settimeout(5)
        self._battle_slot = False
        self._battle_requests = 0

    def finish(self):
        try:
            super().finish()
        finally:
            if self._battle_slot:
                self.battle_slots.release()
                self._battle_slot = False

    def run_wsgi(self):
        if self.command != 'POST' or urlsplit(self.path).path != '/api/battle/exchange':
            return super().run_wsgi()
        lengths = self.headers.get_all('Content-Length', [])
        if self.headers.get('Transfer-Encoding') or len(lengths) != 1 or not lengths[0].isdecimal():
            self.close_connection = True
            self.send_error(400, 'A single content length is required')
            return
        length = int(lengths[0])
        if not 1 <= length <= 1572864:
            self.close_connection = True
            self.send_error(413)
            return
        if not self._battle_slot:
            if not self.battle_slots.acquire(blocking=False):
                self.close_connection = True
                self.send_error(503)
                return
            self._battle_slot = True
        self._battle_requests += 1
        response = None
        try:
            # Consume exactly one bounded body before dispatch. Failed auth or
            # invalid JSON must never leave bytes to become a second request.
            body = self.rfile.read(length)
            if len(body) != length:
                self.close_connection = True
                return
            environ = self.make_environ()
            environ['wsgi.input'] = io.BytesIO(body)
            response = Response.from_app(self.server.app, environ, buffered=True)
            data = response.get_data()
            keep = (response.status_code == 200 and self.request_version == 'HTTP/1.1'
                    and 'close' not in self.headers.get('Connection', '').lower()
                    and self._battle_requests < 5000)
            self.close_connection = not keep
            self.send_response(response.status_code)
            for name, value in response.headers:
                if name.lower() not in ('content-length', 'connection', 'transfer-encoding'):
                    self.send_header(name, value)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Connection', 'keep-alive' if keep else 'close')
            self.send_header('X-FRXY-Sync', 'keepalive-v1')
            self.end_headers()
            self.wfile.write(data)
            self.wfile.flush()
        except (OSError, ValueError):
            self.close_connection = True
        finally:
            if response is not None:
                response.close()

    def log_request(self, code='-', size='-'):
        # High-rate successful exchanges are measured by client diagnostics.
        if urlsplit(self.path).path == '/api/battle/exchange' and str(code) == '200':
            return
        super().log_request(code, size)
