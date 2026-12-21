import socket
import threading
import unittest
from unittest.mock import patch
from gateway import GatewayServer


class ConcurrentGatewayTests(unittest.TestCase):
    def test_idle_connection_does_not_block_another_player(self):
        release = threading.Event()
        entered = threading.Event()
        def handle(conn, entity_type):
            conn.settimeout(3)
            if conn.recv(1) == b'A':
                entered.set()
                release.wait(3)
            else:
                conn.sendall(b'OK')
        with patch('gateway.serve', side_effect=handle):
            with GatewayServer(('127.0.0.1', 0)) as server:
                worker = threading.Thread(target=server.serve_forever, daemon=True)
                worker.start()
                try:
                    with socket.create_connection(server.server_address, timeout=3) as first:
                        first.sendall(b'A')
                        self.assertTrue(entered.wait(2))
                        with socket.create_connection(server.server_address, timeout=3) as second:
                            second.sendall(b'B')
                            self.assertEqual(second.recv(2), b'OK')
                finally:
                    release.set()
                    server.shutdown()
                    worker.join(3)
