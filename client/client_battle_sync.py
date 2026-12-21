# Python 2.7 native NeoX adapter; loaded only for explicit multiplayer experiments.
# HTTP work happens on a worker; every engine access happens on the game thread.
import json
import math
import threading
import time

DOCS = '/sdcard/Android/data/com.netease.frxy/files/netease/frxy/Documents'
ACTIVE = None


def _bounded_reliable_events(events, count=64, byte_limit=524288):
    """A contiguous prefix, sized only on the network worker's plain data."""
    result = []
    size = 2  # JSON array brackets.
    for event in events[:count]:
        event_size = len(json.dumps(event, separators=(',', ':')).encode('utf8'))
        addition = event_size + (1 if result else 0)
        if size + addition > byte_limit:
            if not result:
                raise ValueError('battle event exceeds batch byte limit')
            break
        result.append(event)
        size += addition
    return result


class BattleConnection(object):
    """Python 2/3 persistent HTTP transport; old close-only servers still work."""
    def __init__(self, config):
        try:
            from urlparse import urlsplit
        except ImportError:
            from urllib.parse import urlsplit
        endpoint = urlsplit(config['url'])
        if endpoint.scheme != 'http' or not endpoint.hostname or endpoint.username or endpoint.password:
            raise ValueError('invalid battle endpoint')
        self.host, self.port = endpoint.hostname, endpoint.port or 80
        self.session = config['session']
        self.connection = None
        self.connections = 0
        self.persistent = False
        self.local_endpoint = self.peer_endpoint = None
        self.server_duration_ms = None
        self.last_http_status = None

    def close_http(self):
        # A server-requested reconnect is not the end of the peer session.
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def close(self):
        self.close_http()

    def exchange(self, payload):
        import socket
        self.server_duration_ms = None
        self.last_http_status = None
        try:
            from httplib import HTTPConnection
        except ImportError:
            from http.client import HTTPConnection
        if self.connection is None:
            self.connection = HTTPConnection(self.host, self.port, timeout=1.5)
            self.connection.connect()
            self.connection.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.connections += 1
            self.local_endpoint = list(self.connection.sock.getsockname()[:2])
            self.peer_endpoint = list(self.connection.sock.getpeername()[:2])
        if payload.get('events'):
            # Size larger prefetch batches here, never on the game thread.
            # Keep the shared outgoing payload and reliable pending queue intact.
            payload = dict(payload)
            payload['events'] = _bounded_reliable_events(payload['events'])
        data = json.dumps(payload, separators=(',', ':')).encode('utf8')
        if len(data) > 1572864:
            raise ValueError('battle request size limit')
        self.connection.request('POST', '/api/battle/exchange', data,
            {'Content-Type': 'application/json', 'Connection': 'keep-alive',
             'Cookie': 'local_session=' + self.session})
        response = self.connection.getresponse()
        self.last_http_status = response.status
        try:
            duration = float(response.getheader('X-Battle-Server-Ms'))
            self.server_duration_ms = duration if 0 <= duration <= 60000 else None
        except (TypeError, ValueError):
            pass
        raw = response.read(2097153)
        self.persistent = not response.will_close
        if response.will_close:
            self.close_http()
        if len(raw) > 2097152:
            raise ValueError('battle response size limit')
        if response.status != 200:
            raise ValueError('battle HTTP status %d' % response.status)
        result = json.loads(raw)
        if isinstance(result, dict) and result.get('authority') != 'server-authority-v1':
            raise ValueError('unexpected battle authority')
        if not isinstance(result, dict):
            raise ValueError('invalid battle response')
        return result, len(data), len(raw)


class HeroSync(object):
    def __init__(self, config):
        import moba
        self.moba = moba
        self.avatar = moba.avatar
        self.config = config
        if config.get('authority') != 'server-authority-v1':
            raise RuntimeError('server authority runtime required')
        self.host = False
        self.me = next(p for p in config['lineup'] if p.get('user_id') == config['user_id'])
        self.remote = next(p for p in config['lineup'] if p.get('user_id') and p['user_id'] != config['user_id'])
        self.lock = threading.Lock()
        self.outgoing = None
        self.incoming = None
        self.running = True
        self.connected = False
        self.bound = False
        self.tick = 0
        self.last_tick = 0
        self.seq = 0
        self.ack = 0
        self.commands = []
        self.entities = {}
        self.avatar_ids = {}
        self.local_avatar_ids = {}
        self.restore = []
        self.error = None
        self.last_response = time.time()
        self.original_offline = moba.combatOffline
        self.created = time.time()
        self.adapter_name = 'server-authority-v1'
        self.network_error = None
        self.network_wake = threading.Event()
        self.network_stop = threading.Event()
        self.next_send = 0
        self.next_status = 0
        self.motion = {}
        self.diagnostic_local_blend = True
        self.diagnostic_local_frame = True
        self.local_motion_token = None
        self.local_motion_callback = None
        self.local_motion_entity = None
        self.local_motion_eid = None
        self.local_motion_driver = None
        self.local_motion_frame = None
        self.network = dict(rtt_ms=0, jitter_ms=0, exchanges=0, failures=0,
                            connections=0, persistent=False, sent_bytes=0, received_bytes=0, diagnostics_enabled=False)
        self.network_label = None
        self.network_root = None
        self.network_label_disabled = False
        self.diagnostic_error = None

    def prepare(self, avatar):
        self.avatar = avatar
        # Existing local battle bootstrap remains responsible for map/asset loading.
        avatar.hero_id = self.me['hero_id']
        avatar.camp = self.me['camp']
        others = iter(p for p in self.config['lineup'] if p['id'] != self.me['id'])
        infos = self.moba.battle_infos['playerinfos']
        if len(infos) != len(self.config['lineup']):
            raise RuntimeError('battle lineup size mismatch')
        for aid in sorted(infos):
            entry = self.me if aid == avatar.id else next(others)
            self.avatar_ids[aid] = entry['id']
            self.local_avatar_ids[entry['id']] = aid
            infos[aid].update(hero_id=entry['hero_id'], camp=entry['camp'],
                              name=entry['nickname'].encode('utf8'), player_skill=901)
            av = avatar.all_avatars.get(aid)
            if av:
                av.hero_id = entry['hero_id']
                av.camp = entry['camp']
                av.name = entry['nickname'].encode('utf8')

    def bind(self):
        import moba
        if not moba.player or not moba.player.space:
            return False
        self.space = moba.player.space
        found = {}
        for entry in self.config['lineup']:
            choices = [e for e in self.space.entities.values()
                       if getattr(e, 'IsHero', False) and e.camp == entry['camp']
                       and e.hero_id == entry['hero_id']]
            if len(choices) != 1:
                return False
            found[entry['id']] = choices[0]
        if found[self.me['id']] is not moba.player:
            raise RuntimeError('local control ownership mismatch')
        self.entities = found
        controlled = [found[self.remote['id']]] if self.host else list(found.values())
        for entity in controlled:
            old = entity.ai_control
            entity.ai_control = False
            self.restore.append((entity, 'ai_control', old))
        if not self.host:
            # Online branches suppress local damage/gold authority. This is not a
            # complete world adapter: non-hero entities and skills remain unbound.
            moba.combatOffline = False
            cls = type(moba.player)
            for method in ('_roaming', '_roamingfrom', '_do_idle'):
                original = getattr(cls, method)
                self.restore.append((cls, method, original))
                # Bind each original independently rather than capture the loop variable.
                def wrap(original, stopping):
                    def hook(entity, *args, **kwargs):
                        if entity is moba.player:
                            if stopping:
                                self.queue([0, 0, 0])
                                return original(entity, *args, **kwargs)
                            yaw = args[0]
                            from common_data import GameControllerData as GD
                            direction = [0, 0, 0] if yaw in GD.YAW_STOP_FLAG_GROUPS else [math.sin(yaw), 0, math.cos(yaw)]
                            self.queue(direction)
                            return
                        return original(entity, *args, **kwargs)
                    return hook
                setattr(cls, method, wrap(original, method == '_do_idle'))
        self.request_high_refresh()
        self.bound = True
        self.last_response = time.time()
        return True

    def queue(self, direction):
        if self.host or not self.running:
            return
        if len(self.commands) >= 128:
            self.fail('input queue full')
            return
        if self.commands and self.commands[-1]['direction'] == direction:
            return
        self.seq += 1
        self.commands.append({'seq': self.seq, 'kind': 'move', 'direction': direction})
        self.publish_now()

    def publish_now(self):
        # Called only on the engine thread, including native input callbacks.
        if not self.running or not self.bound:
            return
        payload = self.build_payload()
        with self.lock:
            self.outgoing = payload
            self.network_wake.set()
        self.next_send = time.time() + .05

    def receive_position(self, entity, data):
        import math3d
        target = tuple(data['position'])
        local = entity is self.moba.player
        blend_local = local and not self.host and self.diagnostic_local_blend
        if local and self.local_motion_entity is not None and self.local_motion_entity is not entity:
            self.cancel_local_motion(forget=True)
        if ((local and not blend_local) or not getattr(entity, 'IsHero', False)
                or getattr(entity, 'isDead', False) or data.get('hp', 1) <= 0):
            if local:
                self.cancel_local_motion()
            self.motion.pop(data['id'], None)
            entity.transport(math3d.vector(*target), data['yaw'])
            return
        position = entity.vectorPosition
        origin = (position.x, position.y, position.z)
        now = time.time()
        previous = self.motion.get(data['id'])
        if previous is not None and previous['entity'] is not entity:
            previous = None
        recent = (previous is not None and
                  now-previous.get('last_received', previous['received']) < .25)
        interval = now-previous.get('last_received', previous['received']) if recent else 0
        distance2 = sum((a-b)**2 for a,b in zip(origin, target))
        if (recent and self.connected and previous['target'] == target
                and previous['target_yaw'] == data['yaw'] and distance2 < 40**2):
            previous['last_received'] = now
            # A duplicate target must not restart an unfinished blend. Once it
            # settles, avoid another native height/pathfinding/UI update unless
            # the live transform or a pending native move needs correction.
            if previous['duration'] or self.motion_at_target(entity, target, data['yaw']):
                if blend_local and previous['duration']:
                    self.start_local_motion(data['id'], entity)
                return
        # Gameplay remains authoritative. Blend only living heroes; NPCs,
        # teleports, deaths and the first/reconnected snapshot still snap.
        smooth = distance2 < 40**2 and self.connected and recent
        duration = max(.025, min(.08, interval)) if smooth else 0
        if smooth and blend_local and self.diagnostic_local_frame:
            # The observed applied-snapshot interval reaches 131 ms at P95.
            # A bounded 140 ms visual blend avoids settling before most next
            # packets. This is 60 ms above the old 80 ms ceiling;
            # it never predicts movement beyond an authoritative target.
            duration = .14
        if not duration or distance2 < .000001:
            entity.transport(math3d.vector(*target), data['yaw'])
            duration = 0
        self.motion[data['id']] = dict(entity=entity, start=origin, target=target,
            yaw=float(entity.yaw), target_yaw=data['yaw'], received=now,
            last_received=now, duration=duration)
        if blend_local:
            if duration:
                self.start_local_motion(data['id'], entity)
            else:
                self.cancel_local_motion()

    def request_high_refresh(self):
        # Use the same complete native FPS entry as the game's own settings.
        # No timer wheel, global clock speed or persistent preference changes.
        if getattr(self, 'frame_rate_restore_level', None) is not None:
            return
        self.frame_rate_control = dict(state='unsupported', target=120)
        self.frame_rate_restore_level = None
        try:
            import game3d
            import ClientConst
            import ClientUtility
            rates = game3d.get_supported_frame_rates()
            rates = [float(rate) for rate in rates]
            if not rates or max(rates) < 119:
                return
            previous = float(ClientConst.FRAME_RATE)
            self.frame_rate_control['previous'] = previous
            if previous >= 119:
                self.frame_rate_control['state'] = 'already_120'
                return
            if previous not in (30., 60., 80., 90.):
                self.frame_rate_control['state'] = 'unknown_previous_rate'
                return
            level = 0 if previous == 30 else 1 if previous == 60 else 2
            if float(ClientUtility._calc_frame_rate(level)[0]) != previous:
                self.frame_rate_control['state'] = 'nonreversible_previous_rate'
                return
            self.frame_rate_restore_level = level
            ClientUtility.set_frame_rate(3)
            self.frame_rate_control['state'] = 'requested_120'
        except Exception as error:
            self.frame_rate_control['state'] = 'unavailable:' + type(error).__name__
            # The entry updates multiple native limits; restore after a partial
            # failure as well, without exposing SDK error text in diagnostics.
            self.restore_frame_rate()

    def restore_frame_rate(self):
        level = getattr(self, 'frame_rate_restore_level', None)
        self.frame_rate_restore_level = None
        if level is None:
            return
        try:
            import ClientConst
            import ClientUtility
            if float(ClientConst.FRAME_RATE) == 120:
                ClientUtility.set_frame_rate(level)
        except Exception:
            pass


    def cancel_local_motion(self, forget=False):
        handle = getattr(self, 'local_motion_callback', None)
        entity = getattr(self, 'local_motion_entity', None)
        eid = getattr(self, 'local_motion_eid', None)
        motions = getattr(self, 'motion', {})
        self.local_motion_token = None
        self.local_motion_callback = None
        self.local_motion_entity = None
        self.local_motion_eid = None
        self.local_motion_driver = None
        self.local_motion_frame = None
        if forget and motions.get(eid, {}).get('entity') is entity:
            motions.pop(eid, None)
        if handle is not None:
            try:
                self.moba.cancel_callback(handle)
            except Exception:
                pass

    def local_motion_valid(self, entity, eid):
        return (self.running and self.bound and self.connected and not self.host
                and self.diagnostic_local_blend and entity is self.moba.player
                and self.entities.get(eid) is entity
                and getattr(self.moba, '_local_hero_sync', self) is self
                and getattr(entity, 'space', None) is getattr(self, 'space', None)
                and not getattr(entity, 'isDead', False)
                and not getattr(entity, 'is_pool_prepare', False))

    def start_local_motion(self, eid, entity):
        if not self.local_motion_valid(entity, eid):
            self.cancel_local_motion(forget=True)
            return
        if (self.local_motion_token is not None
                and self.local_motion_entity is entity and self.local_motion_eid == eid):
            return
        self.cancel_local_motion()
        token = object()
        self.local_motion_token = token
        self.local_motion_entity, self.local_motion_eid = entity, eid
        self.schedule_local_motion(token)

    def schedule_local_motion(self, token):
        if self.diagnostic_local_frame:
            try:
                import game_frame
                import game3d
                if not callable(game3d.get_frame_count):
                    raise TypeError('native render frame counter unavailable')
                self.local_motion_driver = 'frame'
                # game_frame calls this on the engine thread and retains it
                # only when its result is literally True. No WheelTimer slot.
                game_frame.schedule_on_this_frame(
                    lambda dt: self.tick_local_motion_frame(token), ignore_speed=True)
                return
            except Exception:
                pass
        self.local_motion_driver = 'timer'
        self.schedule_local_motion_timer(token)

    def schedule_local_motion_timer(self, token):
        try:
            self.local_motion_callback = self.moba.callback(.001,
                lambda: self.tick_local_motion(token))
        except Exception:
            # A visual timer unavailable on a native build falls back to the
            # original local snap path instead of leaving a frozen blend.
            entity, eid = self.local_motion_entity, self.local_motion_eid
            self.cancel_local_motion()
            self.diagnostic_local_blend = False
            motion = self.motion.pop(eid, None)
            if motion is not None and motion['entity'] is entity:
                import math3d
                entity.transport(math3d.vector(*motion['target']), motion['target_yaw'])

    def tick_local_motion_frame(self, token):
        if token is not self.local_motion_token or self.local_motion_driver != 'frame':
            return False
        try:
            import game3d
            frame = game3d.get_frame_count()
            if frame is None:
                raise ValueError('native render frame counter unavailable')
        except Exception:
            # Preserve R24 movement if this engine's frame API is unavailable.
            self.local_motion_driver = 'timer'
            self.schedule_local_motion_timer(token)
            return False
        return self.advance_local_motion(token, time.time(), frame)

    def tick_local_motion(self, token):
        if token is not self.local_motion_token:
            return
        self.local_motion_callback = None
        if self.advance_local_motion(token, time.time()):
            self.schedule_local_motion_timer(token)

    def advance_local_motion(self, token, now, frame=None):
        if token is not self.local_motion_token:
            return False
        entity, eid = self.local_motion_entity, self.local_motion_eid
        try:
            motion = self.motion.get(eid)
            if (not self.local_motion_valid(entity, eid) or motion is None
                    or motion['entity'] is not entity):
                self.cancel_local_motion(forget=True)
                return False
            if frame is not None:
                if frame == self.local_motion_frame:
                    return True
                self.local_motion_frame = frame
            self.smooth_motion(motion, now)
            current = self.motion.get(eid)
            if token is not self.local_motion_token:
                return False
            if (self.local_motion_valid(entity, eid) and current is not None
                    and current['entity'] is entity and current['duration']):
                return True
            else:
                self.cancel_local_motion()
                return False
        except Exception as error:
            self.cancel_local_motion(forget=True)
            self.fail(type(error).__name__ + ': ' + str(error))
            return False

    @staticmethod
    def motion_at_target(entity, target, yaw):
        try:
            position = entity.vectorPosition
            pending = getattr(entity, 'target_pos', position)
            target_yaw = getattr(entity, 'target_yaw', entity.yaw)
            return ((position.x, position.y, position.z) == target
                    and (pending.x, pending.y, pending.z) == target
                    and not getattr(entity, 'local_move', False)
                    and abs((entity.yaw-yaw+math.pi) % (2*math.pi)-math.pi) < .000001
                    and abs((target_yaw-yaw+math.pi) % (2*math.pi)-math.pi) < .000001)
        except Exception:
            return False

    def smooth_positions(self, now):
        if not self.connected or self.host:
            self.cancel_local_motion()
            self.motion.clear()
            return
        if (self.local_motion_entity is not None and
                not self.local_motion_valid(self.local_motion_entity, self.local_motion_eid)):
            self.cancel_local_motion(forget=True)
        for eid, motion in list(self.motion.items()):
            entity = motion['entity']
            if self.entities.get(eid) is not entity or getattr(entity, 'is_pool_prepare', False):
                del self.motion[eid]
                continue
            if entity is self.moba.player:
                if not self.diagnostic_local_blend:
                    del self.motion[eid]
                # Only the independent visual timer advances the local hero.
                # The original pump keeps its existing remote-hero cadence.
                continue
            duration = motion['duration']
            if not duration:
                continue
            if getattr(entity, 'isDead', False):
                motion['duration'] = 0
                continue
            self.smooth_motion(motion, now)

    @staticmethod
    def smooth_motion(motion, now):
        import math3d
        duration = motion['duration']
        if not duration:
            return
        alpha = max(0, min(1., (now-motion['received']) / duration))
        if not alpha:
            return
        point = [a+(b-a)*alpha for a,b in zip(motion['start'], motion['target'])]
        turn = (motion['target_yaw']-motion['yaw']+math.pi) % (2*math.pi)-math.pi
        motion['entity'].transport(math3d.vector(*point), motion['yaw']+turn*alpha)
        if alpha >= 1:
            motion['duration'] = 0

    def update_network_label(self):
        if self.network_label_disabled:
            return
        try:
            manager = self.moba.g_ui_mgr
            battle = next((ui for ui in manager.cur_ui_names.values()
                           if ui.__class__.__name__ == 'BattleUI'), None)
            root = getattr(battle, 'widget', None)
            if root is None:
                return
            if root is not self.network_root:
                if self.network_label is not None:
                    self.network_label.removeFromParent()
                from cocosui import cc, ccui
                label = ccui.Text.create('', '', 20)
                size = root.getContentSize()
                label.setPosition(cc.Vec2(size.width*.55, size.height-55))
                label.setLocalZOrder(10000)
                root.addChild(label)
                self.network_label = label
                self.network_root = root
            metrics = self.network
            value = (u'\u8054\u673a %.0fms | \u6296\u52a8 %.0fms | %s' %
                (metrics['rtt_ms'], metrics['jitter_ms'],
                 u'\u957f\u8fde\u63a5' if metrics['persistent'] else u'\u91cd\u8fde'))
            if metrics.get('diagnostics_enabled'):
                value += u' | \u8bca\u65ad\u8bb0\u5f55\u4e2d'
            if self.error:
                value = u'\u8054\u673a\u5df2\u4e2d\u65ad\uff0c\u8bf7\u91cd\u5f00\u5bf9\u5c40'
            elif not self.connected:
                value = u'\u8054\u673a\u7b49\u5f85\u4e2d'
            self.network_label.setString(value.encode('utf8'))
        except Exception:
            self.network_label_disabled = True
            print('[LOCAL_SYNC_METRICS_UI_UNAVAILABLE]')

    def read_snapshot(self):
        self.tick += 1
        entities = []
        for eid, entity in self.entities.items():
            pos = entity.vectorPosition
            data = {'id': eid, 'hero_id': entity.hero_id, 'camp': entity.camp,
                    'position': [pos.x, pos.y, pos.z], 'yaw': float(entity.yaw)}
            for field in ('hp', 'mp', 'gold', 'total_gold', 'level'):
                value = getattr(entity, field, None)
                if isinstance(value, (int, float)):
                    data[field] = value
            entities.append(data)
        return {'tick': self.tick, 'game_time': float(self.space.game_time), 'entities': entities}

    def apply(self, response):
        import math3d
        from common_data import GameControllerData as GD
        self.connected = response['control_sync_connected']
        if response['status'] == 'aborted':
            self.fail('peer disconnected')
            return
        if self.host:
            remote = self.entities[self.remote['id']]
            if not self.connected:
                remote.hero_update_pos(remote.position[0], GD.YAW_STOP_FLAG, remote.position[2], 0)
                return
            for command in response['commands']:
                if command['seq'] <= self.ack:
                    continue
                if command['kind'] != 'move':
                    raise RuntimeError('native skill/equipment adapter not bound')
                dx, _, dz = command['direction']
                yaw = math.atan2(dx, dz) if dx or dz else GD.YAW_STOP_FLAG
                remote.hero_update_pos(remote.position[0], yaw, remote.position[2], yaw)
                remote.update_move()
                self.ack = command['seq']
        else:
            self.commands = [c for c in self.commands if c['seq'] > response['acked_input']]
            frame = response.get('snapshot')
            if not frame or frame['tick'] <= self.last_tick:
                return
            if set(e['id'] for e in frame['entities']) != set(self.entities):
                raise RuntimeError('snapshot entity set mismatch')
            for data in frame['entities']:
                entity = self.entities[data['id']]
                if (entity.hero_id, entity.camp) != (data['hero_id'], data['camp']):
                    raise RuntimeError('snapshot identity mismatch')
            for data in frame['entities']:
                entity = self.entities[data['id']]
                self.receive_position(entity, data)
                for field in ('hp', 'mp', 'gold', 'total_gold', 'level'):
                    if field in data:
                        setattr(entity, field, data[field])
            self.last_tick = frame['tick']

    def worker(self):
        transport = BattleConnection(self.config)
        diagnostics = None
        try:
            from local_network_diagnostics import Reporter
            if self.config.get('network_diagnostics_enabled', True):
                diagnostics = Reporter(self.config)
                self.network['diagnostics_enabled'] = True
        except Exception:
            pass
        failures = 0
        last_rtt = None
        while self.running:
            with self.lock:
                payload = self.outgoing
                self.outgoing = None
                self.network_wake.clear()
            if payload is None:
                self.network_wake.wait(.25)
                continue
            try:
                started = time.time()
                result, sent, received = transport.exchange(payload)
                rtt = max(0, (time.time()-started)*1000)
                failures = 0
                with self.lock:
                    metrics = self.network
                    metrics['rtt_ms'] = rtt if last_rtt is None else metrics['rtt_ms']*.8+rtt*.2
                    if last_rtt is not None:
                        metrics['jitter_ms'] = metrics['jitter_ms']*.8+abs(rtt-last_rtt)*.2
                    metrics['exchanges'] += 1
                    metrics['sent_bytes'] += sent
                    metrics['received_bytes'] += received
                    metrics['connections'] = transport.connections
                    metrics['persistent'] = transport.persistent
                    self.incoming = result
                last_rtt = rtt
                if diagnostics is not None:
                    try:
                        diagnostics.observe(rtt=rtt, transport=transport, payload=payload, result=result)
                    except Exception:
                        pass
            except Exception as error:
                transport.close_http()
                failures += 1
                # Never include exception text, credentials or URLs in diagnostics.
                reason = type(error).__name__
                if diagnostics is not None:
                    try:
                        diagnostics.observe(error=reason, transport=transport, payload=payload)
                    except Exception:
                        pass
                with self.lock:
                    self.network['failures'] += 1
                    self.network['persistent'] = False
                    self.incoming = {'network_error': reason}
                self.network_stop.wait(min(1., .15*failures))
        transport.close()
        if diagnostics is not None:
            diagnostics.close()

    def fail(self, message):
        self.halt_remote()
        self.error = message
        self.connected = False
        self.running = False
        self.cancel_local_motion(forget=True)
        self.restore_frame_rate()
        self.report_status()
        self.update_network_label()

    def report_status(self):
        # Optional disk/UI diagnostics must never stop the live transport.
        try:
            self.write_status()
            self.diagnostic_error = None
        except Exception as error:
            if self.diagnostic_error is None:
                print('[LOCAL_SYNC_DIAGNOSTIC_ERROR]')
            self.diagnostic_error = type(error).__name__

    def halt_remote(self):
        if self.host and self.bound:
            from common_data import GameControllerData as GD
            remote = self.entities.get(self.remote['id'])
            if remote:
                remote.hero_update_pos(remote.position[0], GD.YAW_STOP_FLAG, remote.position[2], 0)
                remote.update_move()

    def recovery_pause(self, pause):
        """Pause the authoritative simulation, while the network pump runs."""
        if not self.host or not self.bound:
            return
        owned = getattr(self, '_recovery_pause_owned', False)
        if pause and not owned:
            clock = self.moba.time
            if getattr(clock, 'time_scale', 1) != 1:
                return  # Respect a pause owned by the game or player.
            self.space.battle_pause()
            clock.time_scale = 0
            self._recovery_pause_owned = True
        elif not pause and owned:
            self.moba.time.time_scale = 1
            self.space.battle_resume()
            self._recovery_pause_owned = False

    def write_status(self):
        status = {'bound': self.bound, 'running': self.running, 'host': self.host,
                  'connected': self.connected, 'tick': self.tick, 'applied_tick': self.last_tick,
                  'ack_input': self.ack, 'queued_inputs': len(self.commands), 'error': self.error,
                  'network_error': self.network_error,
                  'network': dict(self.network),
                  'capability': 'hero movement and numeric state prototype', 'battle_connected': False}
        status['frame_rate_control'] = dict(getattr(self, 'frame_rate_control', {}))
        status['has_player'] = bool(self.moba.player)
        status['avatar_id'] = repr(getattr(self.avatar, 'id', None))
        status['loading_progress'] = repr(getattr(self.avatar, 'loading_progress', None))
        if self.moba.player and self.moba.player.space:
            status['heroes'] = [(getattr(e, 'hero_id', 0), getattr(e, 'camp', 0), bool(getattr(e, 'IsHero', False)))
                for e in self.moba.player.space.entities.values() if getattr(e, 'hero_id', 0)]
        with open(DOCS + '/local_battle_sync_status.json', 'wb') as stream:
            stream.write(json.dumps(status))

    def pump(self):
        if not self.running:
            return
        try:
            if not self.bound and not self.bind():
                avatar = self.avatar
                progress = getattr(avatar, 'loading_progress', {})
                player = self.moba.player
                if avatar and player and progress.get(player.id, 0) >= 1:
                    # These are local bootstrap AI placeholders. The real remote
                    # peer remains gated separately by BattleSync.exchange.
                    for aid in list(avatar.all_avatars):
                        if aid != avatar.id:
                            avatar.local_update_loading(aid, 1.0)
                if time.time() - self.created > 120:
                    self.fail('native entity binding timeout')
                    return
                self.report_status()
                self.moba.callback(.2, self.pump)
                return
            with self.lock:
                response = self.incoming
                self.incoming = None
            if response and 'network_error' not in response:
                self.network_error = None
                self.last_response = time.time()
                ack_before = (self.ack, getattr(self, 'event_ack', 0))
                self.apply(response)
                if not self.running:
                    return
                if ack_before != (self.ack, getattr(self, 'event_ack', 0)):
                    self.next_send = 0
            elif response:
                self.network_error = response['network_error']
            if time.time() - self.last_response > 2:
                self.connected = False
                self.halt_remote()
            if self.connected:
                self._recovery_was_connected = True
                self.recovery_pause(False)
            elif getattr(self, '_recovery_was_connected', False):
                self.recovery_pause(True)
            # Retry transient transport failures while the server retains the
            # match. This does not reconstruct state after a process restart.
            if time.time() - self.last_response > 45:
                self.fail('network timeout; restart battle required')
                return
            now = time.time()
            self.smooth_positions(now)
            if now >= self.next_send:
                self.publish_now()
            if now >= self.next_status:
                self.report_status()
                self.update_network_label()
                self.next_status = now+1
            # This must keep running while the simulation clock is paused.
            self.moba.callback(1./60, self.pump, False)
        except Exception as error:
            import traceback
            traceback.print_exc()
            self.fail(type(error).__name__ + ': ' + str(error))

    def build_payload(self):
        payload = {'match_id': self.config['match_id'], 'bound': self.bound, 'adapter': self.adapter_name}
        if self.host:
            payload.update(snapshot=self.read_snapshot(), ack_input=self.ack)
        else:
            payload['commands'] = self.commands[:32]
            # Only acknowledge an applied frame. WorldSync can defer a received
            # snapshot until its reliable spawn/state events have been applied.
            payload['snapshot_tick'] = self.last_tick
        return payload

    def stop(self):
        self.running = False
        self.recovery_pause(False)
        self.cancel_local_motion(forget=True)
        self.restore_frame_rate()
        for name in ('network_stop', 'network_wake'):
            event = getattr(self, name, None)
            if event is not None:
                event.set()
        getattr(self, 'motion', {}).clear()
        if getattr(self, 'network_label', None) is not None:
            try:
                self.network_label.removeFromParent()
            except Exception:
                pass
            self.network_label = None
        for obj, name, value in reversed(self.restore):
            try:
                # Settlement destroys native areas before the lobby is entered.
                # Class hooks still need restoring, but dead entity properties
                # must not invoke their network-backed descriptors.
                destroyed = getattr(obj, 'is_destroyed', None)
                if not isinstance(obj, type) and callable(destroyed) and destroyed():
                    continue
                if name == 'ai_control' and hasattr(obj, 'area') and obj.area is None:
                    continue
                setattr(obj, name, value)
            except ReferenceError:
                continue
        self.restore = []
        self.moba.combatOffline = self.original_offline


def launch(config):
    """Defer native battle setup until an authenticated avatar is available."""
    import moba
    token = object()
    moba._local_sync_launch_token = token
    deadline = time.time() + 90
    ready_since = [None]
    def ready():
        if moba._local_sync_launch_token is not token:
            return
        state = getattr(getattr(moba, 'g_game_ctrl', None), 'current_state', None)
        lobby_ready = (moba.avatar is not None and state.__class__.__name__ == 'HomeBaseState'
                       and getattr(moba, 'main_city_scene', None) is not None)
        if not lobby_ready:
            ready_since[0] = None
            if time.time() >= deadline:
                with open(DOCS + '/local_battle_sync_status.json', 'wb') as stream:
                    stream.write(json.dumps(dict(running=False, bound=False,
                        error='authenticated lobby unavailable', battle_connected=False)))
                return
            moba.callback(.5, ready)
            return
        if ready_since[0] is None:
            ready_since[0] = time.time()
        if time.time() - ready_since[0] < 2:
            moba.callback(.5, ready)
            return
        sync = start(config)
        moba._local_hero_sync = sync
        sync.avatar.init_local_battle(123,
            match_data={'skip_match': False, 'fake_match_time': 1},
            select_hero_data={'skip_select_hero': True, 'tutorial_hero_id': sync.me['hero_id'], 'tutorial_player_skill': 901},
            camp=sync.me['camp'])
    ready()


def start(config):
    global ACTIVE
    import moba
    previous = getattr(moba, '_local_hero_sync', None)
    if previous:
        previous.stop()
    if ACTIVE:
        ACTIVE.stop()
    sync_class = HeroSync
    if config.get('world_sync'):
        import imp, sys
        world_module = sys.modules.get('local_world_sync')
        if world_module is None:
            world_module = imp.load_source('local_world_sync', DOCS + '/local_world_sync.py')
        sync_class = world_module.WorldSync
    ACTIVE = sync_class(config)
    thread = threading.Thread(target=ACTIVE.worker)
    thread.daemon = True
    thread.start()
    ACTIVE.pump()
    def enter():
        try:
            if ACTIVE.running and not ACTIVE.moba.player:
                ACTIVE.avatar.local_battle_start()
        except Exception as error:
            ACTIVE.fail(type(error).__name__ + ': ' + str(error))
    ACTIVE.moba.callback(2, enter)
    return ACTIVE
