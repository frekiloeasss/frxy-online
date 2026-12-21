"""Authenticated two-player staging. A room is not a connected game battle."""
import copy
import secrets
import threading
import time
import math
import json
from pathlib import Path
from lanes import LANES, complete_team

# common_data.summoner_skill_ins_data (5482): native ordinary MOBA menu.
PLAYER_SKILLS = frozenset((901, 904, 906, 908, 914, 915, 36001))
SELECTION_CATALOG = json.loads(Path(__file__).with_name('selection_catalog.json').read_text('utf8'))
RUNE_IDS = frozenset(SELECTION_CATALOG['rune_ids'])
DEFAULT_RUNES = SELECTION_CATALOG['default_runes']


class RoomError(ValueError):
    pass


def normalize_runes(value):
    # Native Config.slot_id_to_rune_type = {0:4, 1:3, 2:3, 3:0, 4:1, 5:2}.
    # The final digit identifies the slot kind. The two deputy slots reject the
    # same rune ID; members have one red, one yellow, and one blue slot.
    if not isinstance(value, dict) or len(value) != 6:
        raise RoomError('请选择完整的六槽应援方案')
    normalized = {}
    kinds = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0}
    for raw_id, count in value.items():
        if type(raw_id) is int:
            ident = raw_id
        elif isinstance(raw_id, str) and len(raw_id) <= 16 and raw_id.isascii() and raw_id.isdecimal():
            ident = int(raw_id)
        else:
            raise RoomError('无效应援编号')
        if ident not in RUNE_IDS or str(ident) in normalized or type(count) is not int or count != 1:
            raise RoomError('请选择已开放且不重复的应援')
        normalized[str(ident)] = 1
        kinds[ident % 10] += 1
    if kinds != {0: 1, 1: 1, 2: 1, 3: 2, 4: 1}:
        raise RoomError('应援需要一位团长、两位不同副团长及红黄蓝成员各一位')
    return normalized


class Rooms:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.RLock()
        self.rooms = {}
        self.membership = {}

    def _expire(self):
        for code, room in list(self.rooms.items()):
            if self.clock() - room['touched'] > 900:
                self._close(code)

    def _close(self, code):
        room = self.rooms.pop(code)
        for uid in room['players']:
            self.membership.pop(uid, None)

    def _get(self, uid):
        self._expire()
        code = self.membership.get(uid)
        if code not in self.rooms:
            raise RoomError('尚未加入房间')
        room = self.rooms[code]
        room['touched'] = self.clock()
        self._advance_selection(room)
        return room

    def _view(self, room):
        view = copy.deepcopy({k: v for k, v in room.items() if k != 'touched' and not k.startswith('_')})
        if room['phase'] == 'selecting':
            view['selection_remaining_ms'] = max(0, math.ceil((room['_selection_deadline'] - self.clock()) * 1000))
        return view

    def _advance_selection(self, room):
        if room['phase'] == 'selecting' and self.clock() >= room['_selection_deadline']:
            players = list(room['players'].values())
            for p in players:
                p['ready'] = True
            self._begin_match(room, players)
            room['revision'] += 1

    @staticmethod
    def _player(role, camp, loadout_sync=False):
        return {'user_id': role['user_id'], 'num_id': role['num_id'],
                'nickname': role['nickname'], 'hero_id': role['display_hero'],
                'fashion_id': role.get('equipped_skins', {}).get(role['display_hero'], 0),
                'player_skill': role.get('player_skill', 901) if type(role.get('player_skill', 901)) is int and role.get('player_skill', 901) in PLAYER_SKILLS else 901,
                'selected': False,
                'loadout_sync': loadout_sync,
                'rune_info': normalize_runes(role.get('rune_info', DEFAULT_RUNES)),
                'camp': camp, 'ready': False, 'loaded': False, 'lane': 'auto', 'lane_revision': 0}

    def create(self, role, teams='opponents', native=False, transport='auto', loadout_sync=False):
        if type(native) is not bool:
            raise RoomError('无效房间类型')
        if type(loadout_sync) is not bool:
            raise RoomError('无效加载配置能力')
        if transport not in ('auto', 'server'):
            raise RoomError('无效连接方式')
        explicit_server_start = transport == 'server' and native
        transport = 'server'  # Legacy auto cannot enable peer negotiation.
        if teams not in ('opponents', 'together'):
            raise RoomError('无效队伍设置')
        with self.lock:
            self._expire()
            uid = role['user_id']
            if uid in self.membership:
                raise RoomError('请先离开当前房间')
            if len(self.rooms) >= 256:
                raise RoomError('房间数量已达上限')
            code = str(1000 + secrets.randbelow(9000)) if native else ('%06d' % secrets.randbelow(1000000))
            while code in self.rooms:
                code = str(1000 + secrets.randbelow(9000)) if native else ('%06d' % secrets.randbelow(1000000))
            room = {'code': code, 'host': uid, 'teams': teams,
                    'phase': 'waiting', 'revision': 1, 'battle_connected': False, 'native': native,
                    'transport': transport, '_explicit_server_start': explicit_server_start,
                    'players': {uid: self._player(role, 1, loadout_sync)}, 'match': None,
                    '_owned': {uid: list(role['heroes'])},
                    '_equipped': {uid: dict(role.get('equipped_skins', {}))},
                    'touched': self.clock()}
            self.rooms[code] = room
            self.membership[uid] = code
            return self._view(room)

    def join(self, role, code, loadout_sync=False):
        if type(loadout_sync) is not bool:
            raise RoomError('无效加载配置能力')
        if not isinstance(code, str) or len(code) not in (4, 6) or not code.isascii() or not code.isdigit():
            raise RoomError('请输入四位或六位房间码')
        with self.lock:
            self._expire()
            uid = role['user_id']
            if self.membership.get(uid) == code:
                return self._view(self._get(uid))
            if uid in self.membership:
                raise RoomError('请先离开当前房间')
            room = self.rooms.get(code)
            if not room or room['phase'] != 'waiting' or len(room['players']) >= 2:
                raise RoomError('房间不存在、已满或已开始准备')
            room['players'][uid] = self._player(role, 1 if room['teams'] == 'together' else 2, loadout_sync)
            room['_owned'][uid] = list(role['heroes'])
            room.setdefault('_equipped', {})[uid] = dict(role.get('equipped_skins', {}))
            self.membership[uid] = code
            room['revision'] += 1
            room['touched'] = self.clock()
            if room.get('_explicit_server_start', False):
                try:
                    return self.start(room['host'], room['revision'])
                except RoomError:
                    # A failed auto-start must not leave the joining account stuck.
                    room['players'].pop(uid)
                    room['_owned'].pop(uid)
                    room['_equipped'].pop(uid)
                    self.membership.pop(uid, None)
                    raise
            return self._view(room)

    def state(self, uid):
        with self.lock:
            return self._view(self._get(uid))

    def select(self, role, hero=None, fashion=None, player_skill=None, confirm=False, rune_info=None):
        if type(confirm) is not bool:
            raise RoomError('无效选人确认参数')
        if player_skill is not None and (type(player_skill) is not int or player_skill not in PLAYER_SKILLS):
            raise RoomError('请选择有效的召唤师技能')
        runes = normalize_runes(rune_info) if rune_info is not None else None
        with self.lock:
            room = self._get(role['user_id'])
            if (room['phase'] in ('loading', 'awaiting_adapter') and hero is None and
                    fashion is None and player_skill is not None and not confirm and runes is None):
                return self._loading_skill(room, role['user_id'], player_skill)
            if room['phase'] not in ('waiting', 'selecting'):
                raise RoomError('加载阶段不能修改选人')
            me = room['players'][role['user_id']]
            hero = me['hero_id'] if hero is None else hero
            if type(hero) is not int or hero not in role['heroes']:
                raise RoomError('请选择已拥有的英雄')
            if fashion is None:
                # A skill change or a second confirmation must not reset a skin
                # preview. A different hero starts with that hero's equipped skin.
                fashion = me['fashion_id'] if hero == me['hero_id'] else role.get('equipped_skins', {}).get(hero, 0)
            if type(fashion) is not int or fashion and not any(
                    s['hero_id'] == hero and s['fashion_id'] == fashion for s in role.get('skins', [])):
                raise RoomError('请选择已拥有的对应英雄皮肤')
            if any(p['user_id'] != me['user_id'] and p['camp'] == me['camp'] and p['hero_id'] == hero
                   for p in room['players'].values()):
                raise RoomError('同队不能选择相同英雄')
            changed = (me['hero_id'] != hero or me['fashion_id'] != fashion or
                       player_skill is not None and me['player_skill'] != player_skill or
                       runes is not None and me['rune_info'] != runes)
            me['hero_id'] = hero
            me['fashion_id'] = fashion
            if player_skill is not None:
                me['player_skill'] = player_skill
            if runes is not None:
                me['rune_info'] = runes
            if changed or confirm:
                me['selected'] = confirm
                for player in room['players'].values():
                    player['ready'] = False
            room['_owned'][role['user_id']] = list(role['heroes'])
            room['_equipped'][role['user_id']] = dict(role.get('equipped_skins', {}))
            room['revision'] += 1
            return self._view(room)

    def _loading_skill(self, room, uid, skill):
        """Only a skill can change after hero/skin/AI lineup has been built.

        The transport freezes this manifest when both clients acknowledge that
        they applied its latest revision. A room's loading phase itself persists
        throughout battle, so it is not sufficient authorization to change it.
        """
        match = room['match']
        me = room['players'][uid]
        if not match.get('loadout_sync', False):
            raise RoomError('双方更新客户端后才能在加载阶段切换技能')
        if skill == me['player_skill']:
            return self._view(room)
        if match.get('loadout_locked', False):
            raise RoomError('双方已进入战斗，不能修改召唤师技能')
        me['player_skill'] = skill
        for rows in (match['lineup'], match['humans']):
            for player in rows:
                if player['user_id'] == uid:
                    player['player_skill'] = skill
        match['loadout_revision'] = match.get('loadout_revision', 1) + 1
        room['revision'] += 1
        return self._view(room)

    def ready(self, uid, ready, revision):
        if type(ready) is not bool or type(revision) is not int:
            raise RoomError('无效准备参数')
        with self.lock:
            room = self._get(uid)
            if room['phase'] != 'waiting' or revision != room['revision']:
                raise RoomError('房间已变化，请刷新后重新准备')
            if len(room['players']) != 2:
                raise RoomError('请等待第二名玩家')
            players = list(room['players'].values())
            if players[0]['camp'] == players[1]['camp'] and players[0]['hero_id'] == players[1]['hero_id']:
                raise RoomError('同队不能选择相同英雄')
            room['players'][uid]['ready'] = ready
            room['revision'] += 1
            if all(p['ready'] for p in players) and not room.get('native'):
                self._begin_match(room, players)
            return self._view(room)

    def lane(self, uid, lane, revision):
        if lane not in LANES + ('auto',):
            raise RoomError('无效分路')
        with self.lock:
            room = self._get(uid)
            if room['phase'] not in ('waiting', 'selecting') or type(revision) is not int or revision > room['revision'] or revision < room['players'][uid]['lane_revision']:
                raise RoomError('房间已变化或已开始，请刷新后重新选路')
            me = room['players'][uid]
            if lane != 'auto' and any(p['user_id'] != uid and p['camp'] == me['camp'] and p['lane'] == lane for p in room['players'].values()):
                raise RoomError('该位置已被队友选择，可申请交换')
            me['lane'] = lane
            me['lane_revision'] = room['revision'] + 1
            room.pop('lane_swap', None)
            for p in room['players'].values():
                p['ready'] = False
            room['revision'] += 1
            return self._view(room)

    def swap_lane(self, uid, operation, revision, target=None, swap_id=None):
        with self.lock:
            room = self._get(uid)
            if room['phase'] not in ('waiting', 'selecting') or type(revision) is not int or not 0 <= revision <= room['revision']:
                raise RoomError('换位请求已过期，请刷新后重试')
            me = room['players'][uid]
            if operation == 'request':
                other = room['players'].get(target) if type(target) is int else None
                if not other or target == uid or me['camp'] != other['camp'] or me['lane'] not in LANES or other['lane'] not in LANES:
                    raise RoomError('双方先选择同队的两个不同位置，再申请交换')
                if revision < max(me['lane_revision'], other['lane_revision']):
                    raise RoomError('双方位置已变化，请刷新后重新申请')
                if room.get('lane_swap'):
                    raise RoomError('已有换位请求待处理')
                room['lane_swap'] = dict(id=secrets.token_hex(8), sender=uid, target=target,
                                         sender_lane=me['lane'], target_lane=other['lane'])
            elif operation in ('accept', 'decline'):
                pending = room.get('lane_swap')
                if not pending or pending['target'] != uid or pending['id'] != swap_id:
                    raise RoomError('无权处理或换位请求已失效')
                if operation == 'accept':
                    sender = room['players'][pending['sender']]
                    sender['lane'], me['lane'] = me['lane'], sender['lane']
                    sender['lane_revision'] = me['lane_revision'] = room['revision'] + 1
                room.pop('lane_swap')
            else:
                raise RoomError('无效换位操作')
            for p in room['players'].values():
                p['ready'] = False
            room['revision'] += 1
            return self._view(room)

    def _begin_match(self, room, players):
        room['phase'] = 'loading'
        room.pop('lane_swap', None)
        room['match'] = {'id': secrets.token_hex(16), 'seed': secrets.randbelow(2**31),
                         'mode': 123, 'humans': [],
                         'loadout_revision': 1, 'loadout_locked': False,
                         'loadout_sync': all(p.get('loadout_sync', False) for p in players),
                         'transport': 'server',
                         'required_ai': 8, 'adapter': 'pending'}
        lineup = []
        for camp in (1, 2):
            team = [copy.deepcopy(p) for p in players if p['camp'] == camp]
            complete_team(team, camp)
            for player in team:
                player['id'] = len(lineup) + 1
                lineup.append(player)
        room['match']['lineup'] = lineup
        room['match']['humans'] = [copy.deepcopy(p) for p in lineup if p['user_id']]
        for p in room['match']['humans']:
            room['players'][p['user_id']]['lane'] = p['lane']

    def start(self, uid, revision):
        with self.lock:
            room = self._get(uid)
            if uid != room['host']:
                raise RoomError('只有房主可以开始游戏')
            if room['phase'] != 'waiting' or revision != room['revision']:
                raise RoomError('房间已变化，请刷新后重试')
            players = list(room['players'].values())
            if len(players) != 2:
                raise RoomError('请等待第二名玩家加入')
            if room.get('native'):
                used = set()
                chosen = []
                for p in players:
                    available = sorted(set(room['_owned'][p['user_id']]) - used)
                    if not available:
                        raise RoomError('同队需要两个不同的可用英雄')
                    hero = p['hero_id'] if p['hero_id'] in available else available[0]
                    chosen.append(hero)
                    used.add(hero)
                for p, hero in zip(players, chosen):
                    fashion = p['fashion_id'] if p['hero_id'] == hero else room.get('_equipped', {}).get(p['user_id'], {}).get(hero, 0)
                    p.update(hero_id=hero, selected=False, ready=False)
                    p['fashion_id'] = fashion
                room['phase'] = 'selecting'
                room['_selection_deadline'] = self.clock() + 30
                room['revision'] += 1
                return self._view(room)
            if not all(p['ready'] for p in players):
                raise RoomError('请等待两名玩家准备完成')
            self._begin_match(room, players)
            room['revision'] += 1
            return self._view(room)

    def loaded(self, uid, match_id):
        with self.lock:
            room = self._get(uid)
            if room['phase'] not in ('loading', 'awaiting_adapter') or room['match']['id'] != match_id:
                raise RoomError('无效或过期的对局标识')
            room['players'][uid]['loaded'] = True
            room['revision'] += 1
            if all(p['loaded'] for p in room['players'].values()):
                # Fail closed: readiness alone cannot start two independent offline battles.
                room['phase'] = 'awaiting_adapter'
            return self._view(room)

    def leave(self, uid):
        with self.lock:
            room = self._get(uid)
            if uid == room['host']:
                self._close(room['code'])
            else:
                del room['players'][uid]
                room['_owned'].pop(uid, None)
                room.get('_equipped', {}).pop(uid, None)
                room.pop('_selection_deadline', None)
                room.pop('lane_swap', None)
                del self.membership[uid]
                room['phase'] = 'waiting'
                room['match'] = None
                for player in room['players'].values():
                    player.update(ready=False, loaded=False)
                room['revision'] += 1
            return {'left': True}
