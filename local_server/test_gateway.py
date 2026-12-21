import struct
import unittest
from google.protobuf.message import EncodeError
from gateway import frame, message, read_frame, unpack_batch, lobby_reply, rpc_index
from bson import BSON


class FragmentedSocket:
    def __init__(self, data):
        self.data = data
    def recv(self, size):
        chunk, self.data = self.data[:min(size,1)], self.data[min(size,1):]
        return chunk


class GatewayTests(unittest.TestCase):
    def test_captured_native_rpc_and_batch_boundaries(self):
        captured = bytes.fromhex('3900000009000a116c6f63616c74657374656e74303030303110021a0610e6f696b10b2218082c22141212082c220e12051a0308800f12051a0308b808')
        frames = list(unpack_batch(32768, captured+captured))
        self.assertEqual(len(frames), 2)
        req = message('AreaMessage'); req.ParseFromString(frames[0][1])
        self.assertEqual(req.method.index, rpc_index('sync_battle_button'))
        for bad in [captured[:-1], captured+b'\x00', struct.pack('<IH', 2, 32768)]:
            with self.assertRaises(ValueError):
                list(unpack_batch(32768,bad))

    def test_reply_targets_original_entity_and_uses_bson_args(self):
        req = message('AreaMessage', id=b'localplayer00001', guid=2)
        req.method.index = rpc_index('request_daily_task_info')
        name, packet = lobby_reply(9, req.SerializeToString())
        index, body = read_frame(FragmentedSocket(packet))
        reply = message('EntityMessage'); reply.ParseFromString(body)
        self.assertEqual(index, 5)
        self.assertEqual(reply.id, req.id)
        self.assertEqual(reply.method.md5,b'on_get_daily_task_info')
        self.assertEqual(BSON(reply.parameters).decode()['__args'][0]['tasks'],{})
        req.method.index = 123
        self.assertIsNone(lobby_reply(9, req.SerializeToString())[1])

    def test_fragmented_real_connect_reply(self):
        packet=bytes.fromhex('0400000002001001')
        self.assertEqual(frame(2,message('ConnectServerReply',type=1)),packet)
        index,payload=read_frame(FragmentedSocket(packet))
        reply=message('ConnectServerReply');reply.ParseFromString(payload)
        self.assertEqual(index,2)
        self.assertTrue(reply.IsInitialized())
        self.assertEqual(reply.type,1)

    def test_bad_or_incomplete_frames(self):
        for length in (0,1,1024*1024+1):
            with self.assertRaises(ValueError):
                read_frame(FragmentedSocket(struct.pack('<I',length)))
        with self.assertRaises(EOFError):
            read_frame(FragmentedSocket(b'\x04\x00'))

    def test_schema_requires_reply_type(self):
        with self.assertRaises(EncodeError):
            frame(2,message('ConnectServerReply'))


if __name__=='__main__':
    unittest.main()
