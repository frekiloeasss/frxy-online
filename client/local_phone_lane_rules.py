# coding: utf-8
from local_team_lanes import LANES
from local_phone_rooms import RoomError, secret
class LaneRules(object):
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
                room['lane_swap'] = dict(id=secret(8), sender=uid, target=target,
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
