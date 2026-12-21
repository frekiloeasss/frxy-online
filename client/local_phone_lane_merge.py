# coding: utf-8
"""Adapt the verified authoritative lane rules to phone-hosted rooms."""
import copy
import local_phone_rooms as phone
from local_team_lanes import complete_team
from local_phone_lane_rules import LaneRules


def enable():
    cls = phone.PhoneRooms
    previous_identity = phone.identity
    def identity(*args):
        player, skins = previous_identity(*args)
        player.update(lane='auto', lane_revision=0)
        return player, skins
    phone.identity = identity
    def get(room, uid):
        room.state(uid)
        return room.room
    cls._get = get
    cls._view = lambda room, value: room.view()
    # Python 2 class lookup returns an unbound method tied to LaneRules;
    # install its underlying function so PhoneRooms becomes the valid owner.
    cls.lane = getattr(LaneRules.lane, 'im_func', LaneRules.lane)
    cls.swap_lane = getattr(LaneRules.swap_lane, 'im_func', LaneRules.swap_lane)
    old_handle = cls.handle
    def handle(room, uid, path, body):
        if not isinstance(body, dict):
            raise phone.RoomError(u'无效请求')
        if path == '/api/rooms/lane':
            return room.lane(uid, body.get('lane'), body.get('revision'))
        if path == '/api/rooms/lane_swap':
            return room.swap_lane(uid, body.get('operation'), body.get('revision'), body.get('target'), body.get('swap_id'))
        return old_handle(room, uid, path, body)
    cls.handle = handle
    old_begin = cls.begin
    def begin(room):
        old_begin(room)
        lineup = []
        for camp in (1, 2):
            team = [copy.deepcopy(p) for p in room.room['players'].values() if p['camp'] == camp]
            complete_team(team, camp)
            for player in team:
                if player.get('user_id'):
                    # The frozen lane pool used to assign every human 901.
                    source = room.room['players'][player['user_id']]
                    player['player_skill'] = source.get('player_skill', 901)
                    player['rune_info'] = copy.deepcopy(source.get('rune_info', {}))
            for player in team:
                player['id'] = len(lineup)+1
                player.setdefault('fashion_id', 0)
                lineup.append(player)
        match = room.room['match']
        match.update(lineup=lineup, humans=[copy.deepcopy(p) for p in lineup if p['user_id']])
        room.room.pop('lane_swap', None)
        for player in match['humans']:
            room.room['players'][player['user_id']]['lane'] = player['lane']
    cls.begin = begin
    old_leave = cls.leave
    def leave(room, uid):
        room.room.pop('lane_swap', None)
        return old_leave(room, uid)
    cls.leave = leave
