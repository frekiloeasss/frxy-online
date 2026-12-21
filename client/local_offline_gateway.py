# coding: utf-8
"""In-process gateway adapter. No account service or gateway socket is opened."""
import time
from local_offline_assets import Assets

ASSETS = Assets()
STARTED = False

REPLIES = {
    'request_daily_task_info': ('on_get_daily_task_info', [{'tasks': {}, 'cur_score': 0, 'week_cur_score': 0}]),
    'request_daily_reward_task_info': ('on_get_daily_reward_task_info', [{'tasks': {}}]),
    'request_activities_info': ('on_get_activities_info', [{}]),
    'request_activities_red_point_info': ('on_request_activities_red_point_info', [{}]),
    'get_weekly_report': ('on_get_weekly_report', [{}]),
    'query_update_notice_info': ('reply_query_update_notice_info', [{}]),
    'sms_query': ('on_sms_query', [{}]),
    'query_club_apply_and_invite': ('on_query_club_apply_and_invite', [[], []]),
    'query_firstpay_reward_status': ('on_query_firstpay_reward_status', [{}]),
    'pull_gift_messages': ('on_pull_gift_messages', [{}]),
    'query_all_contest_state_records': ('on_query_all_contest_state_records', [{}]),
    'query_all_custom_equip_lists': ('on_get_all_custom_equip_list', [{}]),
    'check_follow_feed_red': ('on_check_follow_feed_red', [False]),
    'query_camp_battle_info': ('on_query_camp_battle_info', [{}]),
}


def dispatch(name, args):
    if name == 'sync_time':
        now = time.time()
        return 'sync_time', [now, now + 28800., -28800.]
    if name in REPLIES:
        return REPLIES[name]
    if name in ('set_favor_hero_list', 'local_select_hero'):
        if len(args) != 1:
            raise ValueError('invalid asset RPC')
        role = ASSETS.favorites(list(args[0])) if name == 'set_favor_hero_list' else ASSETS.select_hero(args[0])
        return 'local_assets_sync', [dict(ok=True, favorites=role['favorites'],
                                        display_hero=role['display_hero'], source=name)]
    if name in ('put_on_dress', 'take_off_dress'):
        if len(args) != 5 or args[2] != 0 or args[4] not in ('', b''):
            raise ValueError('invalid skin RPC')
        hero, context, _, selected, _ = args
        fashion = selected if name == 'put_on_dress' else 0
        properties = ASSETS.wear(hero, fashion)
        return 'local_skins_sync', [dict(ok=True, hero_id=hero, fashion_id=fashion,
                                       context_fashion=context, source=name, properties=properties)]
    return None


class LocalProxy(object):
    def __init__(self, gate, owner):
        self.stub, self.owner, self.getattr_hook = gate, owner, None

    def register_getattr_hook(self, hook):
        self.getattr_hook = hook

    def setowner(self, owner):
        self.owner = owner

    def getownerid(self):
        return self.owner.id if self.owner else None

    def destroy(self):
        self.stub = self.owner = self.getattr_hook = None

    def __getattr__(self, name):
        def call(*args, **kwargs):
            if self.getattr_hook:
                self.getattr_hook(name, args, kwargs)
            import moba
            try:
                reply = dispatch(name, args)
            except (ValueError, TypeError, IOError, OSError):
                moba.show_tip(u'本地存档保存失败，原数据已保留。'.encode('utf8'), 4)
                return
            if reply and self.owner:
                owner, gate = self.owner, self.stub
                def deliver():
                    if not owner.is_destroyed():
                        from bson import BSON
                        gate.entity_message(owner.id, reply[0], -1, BSON.encode({'__args': reply[1]}))
                moba.callback(.01, deliver)
        return call


def enable(env):
    import moba
    from client.AsioGateClient import AsioGateClient
    if not getattr(AsioGateClient, '_phone_offline', False):
        def start(gate, timeout):
            if not hasattr(gate, 'create_entity'):
                gate.status = gate.ST_DISCONNECTED
                return
            gate.clientid = 'phone-local-identity'
            gate.entityid = ''
            gate.reconnectkey = ''
            gate.status = gate.ST_CONNECTING
            gate.connect_reply({}, gate.REPLYTYPE_CONNECTED)
            def create():
                from bson import BSON
                from bson.binary import Binary
                role = ASSETS.role()
                for name, prefix in (('Account', 'acct'), ('PlayerAvatar', 'avtr')):
                    props = ASSETS.properties() if name == 'PlayerAvatar' else {}
                    if 'name' in props:
                        # Py2 BSON otherwise serializes str as text; the native
                        # name property requires the binary value sent by R12.
                        props['name'] = Binary(props['name'])
                    gate.create_entity(name, -1, (prefix + '%012d' % role['user_id']).encode('ascii'), BSON.encode(props))
                print('[PHONE_OFFLINE_ENTITIES_READY]')
            moba.callback(.01, create)
        def on_create(gate, entity):
            gate.entityid = entity.id
            entity.set_server(LocalProxy(gate, entity))
        AsioGateClient.start_game = start
        AsioGateClient.on_create_entity = on_create
        AsioGateClient._phone_offline = True

    def enter():
        global STARTED
        if STARTED:
            return
        try:
            role = ASSETS.role()
        except (ValueError, IOError, OSError):
            moba.show_tip(u'无法读取手机存档，已保留原文件。'.encode('utf8'), 8)
            return
        STARTED = True
        moba._local_room_auth = dict(offline=True, user_id=role['user_id'], url='', session='')
        env['_local_inspect']('0' * 32)
        print('[PHONE_OFFLINE_ENTER]')
    env['_open_local_login'] = env['_offline_resources'].enable(enter)
    def local_server_list(manager):
        manager.pulling_server_list = False
        moba.callback(.1, env['_open_local_login'])
        print('[PHONE_OFFLINE_RESOURCE_GATE]')
    # The login state previously downloaded official region and blacklist data
    # before showing any UI. Local identity has no region/server selection.
    env['ServerManager'].pull_server_list = local_server_list
