import tempfile
import unittest
from pathlib import Path
from server import create_app
from unittest.mock import patch


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'accounts.db'
        self.app = create_app(self.path)
        self.client = self.app.test_client()
        self.credentials = dict(username='tester', password='test-password-3175')

    def tearDown(self):
        self.tmp.cleanup()

    def test_account_session_and_persistence(self):
        self.assertEqual(self.client.get('/api/me').status_code, 401)
        self.assertEqual(self.client.post('/api/register', json=self.credentials).status_code, 201)
        self.assertEqual(self.client.post('/api/register', json=self.credentials).status_code, 409)
        self.assertEqual(self.client.post('/api/login', json=dict(username='tester', password='wrong')).status_code, 401)
        self.assertEqual(self.client.post('/api/login', json=self.credentials).status_code, 200)
        self.assertEqual(self.client.get('/api/me').json['username'], 'tester')
        self.assertEqual(self.client.post('/api/profile', json={'nickname': '本地测试'}).status_code, 200)
        other = create_app(self.path).test_client()
        self.assertEqual(other.get('/api/me').status_code, 401)
        other.post('/api/login', json=self.credentials)
        self.assertEqual(other.get('/api/me').json['nickname'], '本地测试')
        cookie = self.client.get_cookie('local_session').value
        self.client.post('/api/logout', json={})
        self.client.set_cookie('local_session', cookie)
        self.assertEqual(self.client.get('/api/me').status_code, 401)

    def test_validation_and_origin(self):
        self.assertEqual(self.client.post('/api/login', json=[]).status_code, 400)
        self.assertEqual(self.client.post('/api/register', json=self.credentials,
                         headers={'Origin': 'https://example.com'}).status_code, 403)
        self.assertEqual(self.client.post('/api/register', json=dict(username="' OR 1=1", password='12345678')).status_code, 400)
        self.assertEqual(self.client.post('/api/profile', json={'nickname':'x'}).status_code, 401)
        self.assertFalse(self.client.get('/health').json['game_protocol_connected'])

    def test_remote_accounts_cannot_launch_host_emulator(self):
        app = create_app(self.path, network=dict(
            allowed_hosts={'127.0.0.1', 'localhost', '192.0.2.101'},
            advertised_host='192.0.2.101'))
        client = app.test_client()
        remote = dict(base_url='http://192.0.2.101:18765',
                      environ_overrides={'REMOTE_ADDR': '192.0.2.102'})
        self.assertEqual(client.post('/api/register', json=self.credentials, **remote).status_code, 201)
        self.assertEqual(client.post('/api/login', json=self.credentials, **remote).status_code, 200)
        self.assertEqual(client.post('/api/game/ticket', json={}, **remote).status_code, 200)
        self.assertEqual(client.get('/api/servers', **remote).json['servers'][0]['host'], '192.0.2.101')
        with patch('server.game_launch.launch') as launch:
            self.assertEqual(client.post('/api/game/launch', json={}, **remote).status_code, 403)
            self.assertEqual(client.post('/api/game/launch', json={},
                environ_overrides={'REMOTE_ADDR': '192.0.2.102'}).status_code, 403)
            self.assertEqual(client.post('/api/game/launch', json={},
                headers={'X-Forwarded-For': '192.0.2.102'}).status_code, 403)
            launch.assert_not_called()
        self.assertEqual(client.get('/health', base_url='http://evil.example').status_code, 403)
        self.assertEqual(client.post('/api/login', json=self.credentials,
            headers={'Origin': 'http://evil.example'}, **remote).status_code, 403)


if __name__ == '__main__':
    unittest.main()
