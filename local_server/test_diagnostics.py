import copy
import importlib.util
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
sys.path.insert(0,str(ROOT))
from authority_app import create_authority_app
from network_diagnostics import validate,export
spec=importlib.util.spec_from_file_location('client_diagnostics',BASE/'client/client_network_diagnostics.py')
client=importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)

def sample(mid):
    return dict(schema=1,match_id=mid,client_time=1,device=dict(install_id='11111111-2222-4333-8444-555555555555',interfaces=[],mac_status='restricted_or_unavailable'),
        event='sample',metrics=dict(rtt_ms=client.distribution([10,20,30]),server_ms=client.distribution([2,3]),
            exchanges=3,failures=1,connections=2,error_type=None,http_status=200,local=['10.0.2.15',12345],peer=['192.168.1.2',18765],
            applied_tick=2,server_tick=3,acked_input=1,pending_commands=0,last_error_type='TimeoutError',last_error_time=0,
            last_error_http_status=None,battle_status='active',battle_error=None))

class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT,prefix='test-')
        self.root=Path(self.temp.name)
        self.app=create_authority_app(self.root/'accounts.sqlite3',diagnostics_path=self.root/'diagnostics.sqlite3')
        self.store=self.app.extensions['network_diagnostics']
        self.api=self.app.test_client()
        for index in (1,2):
            api=self.api if index==1 else self.app.test_client()
            credentials=dict(username='diag_user_'+str(index),password='test-password')
            self.assertEqual(api.post('/api/register',json=credentials).status_code,201)
            self.assertEqual(api.post('/api/login',json=credentials).status_code,200)
        from game_store import GameStore
        game=GameStore(self.root/'accounts.sqlite3')
        rooms=self.app.extensions['local_rooms']
        room=rooms.create(game.role(1))
        rooms.join(game.role(2),room['code'])
        for uid in (1,2):
            rooms.ready(uid,True,rooms.state(uid)['revision'])
        self.mid=rooms.state(1)['match']['id']

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def test_authenticated_sample_records_socket_ip_not_forged_forwarded_ip(self):
        response=self.api.post('/api/network/diagnostics',json=sample(self.mid),headers={'X-Forwarded-For':'8.8.8.8'},
            environ_overrides={'REMOTE_ADDR':'203.0.113.32','REMOTE_PORT':'12345'})
        self.assertEqual(response.status_code,202)
        self.store.pending.join()
        with closing(sqlite3.connect(self.store.path)) as db:
            uid,ip,port,data=db.execute("SELECT user_id,source_ip,source_port,details FROM network_events WHERE kind='client_sample'").fetchone()
        self.assertEqual((uid,ip,port),(1,'203.0.113.32',12345))
        self.assertEqual(json.loads(data)['device']['mac_status'],'restricted_or_unavailable')
        self.assertNotIn('test-password',data)

    def test_anonymous_foreign_match_and_rapid_reports_are_rejected(self):
        self.assertEqual(self.app.test_client().post('/api/network/diagnostics',json=sample(self.mid)).status_code,401)
        self.assertEqual(self.api.post('/api/network/diagnostics',json=sample('f'*32)).status_code,409)
        self.assertEqual(self.api.post('/api/network/diagnostics',json=sample(self.mid)).status_code,202)
        self.assertEqual(self.api.post('/api/network/diagnostics',json=sample(self.mid)).status_code,429)

    def test_invalid_numbers_secret_fields_and_placeholder_mac_rejected(self):
        invalid=[]
        body=sample(self.mid);body['metrics']['rtt_ms']['p95']=float('nan');invalid.append(body)
        body=sample(self.mid);body['session']='must-not-be-recorded';invalid.append(body)
        body=sample(self.mid);body['metrics']['failures']=None;invalid.append(body)
        body=sample(self.mid);body['device']['interfaces']=[dict(name='wlan0',mac='02:00:00:00:00:00',mac_status='current_interface_address')];invalid.append(body)
        for body in invalid:
            with self.subTest(body=body):
                self.assertEqual(self.api.post('/api/network/diagnostics',json=body).status_code,400)

    def test_local_admin_mac_is_labeled_and_not_used_as_identity(self):
        body=sample(self.mid)
        body['device'].update(mac_status='available',interfaces=[dict(name='eth0',mac='02:ab:cd:ef:01:23',mac_status='current_interface_address',ipv4='10.0.2.15',locally_administered=False)])
        clean=validate(body)
        self.assertTrue(clean['device']['interfaces'][0]['locally_administered'])

    def test_application_timing_http_errors_and_csv_export(self):
        body=dict(match_id=self.mid,adapter='server-authority-v1',bound=True,commands=[])
        response=self.api.post('/api/battle/exchange',json=body)
        self.assertEqual(response.status_code,503)
        self.assertGreaterEqual(float(response.headers['X-Battle-Server-Ms']),0)
        self.assertEqual(self.api.post('/api/network/diagnostics',json=sample(self.mid)).status_code,202)
        self.store.pending.join()
        output=self.root/'diagnostics.csv'
        count=export(self.store.path,output,match_id=self.mid)
        self.assertGreaterEqual(count,2)
        contents=output.read_text('utf-8-sig')
        self.assertIn('rtt_p95_ms',contents)
        self.assertIn('restricted_or_unavailable',contents)
        self.assertNotIn('test-password',contents)
        self.assertEqual(self.api.get('/data/diagnostics.sqlite3').status_code,404)

    def test_install_id_persists_without_readable_mac(self):
        with patch.object(client.os,'listdir',side_effect=OSError):
            first=client.identity(str(self.root))
            second=client.identity(str(self.root))
        self.assertEqual(first['install_id'],second['install_id'])
        self.assertEqual(first['mac_status'],'restricted_or_unavailable')

    def test_rtt_statistics_are_not_claimed_as_icmp_loss(self):
        values=client.distribution([10,20,30,40])
        self.assertEqual(values['average'],25)
        self.assertEqual(values['p95'],40)
        self.assertEqual(values['jitter'],10)
        self.assertIsNone(client.distribution([])['average'])

    def test_failed_upload_keeps_local_journal_without_credentials(self):
        reporter=object.__new__(client.Reporter)
        reporter.docs=str(self.root)
        reporter.config=dict(url='http://127.0.0.1:9',session='PRIVATE_SESSION_MUST_NOT_BE_LOGGED')
        with patch('http.client.HTTPConnection',side_effect=TimeoutError):
            reporter.emit(sample(self.mid))
        text=(self.root/'network-diagnostics.jsonl').read_text('utf8')
        self.assertEqual(json.loads(text)['match_id'],self.mid)
        self.assertNotIn('PRIVATE_SESSION',text)

if __name__=='__main__':
    unittest.main()
