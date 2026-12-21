# coding: utf-8
"""Apply server position assignments to native AI initialization and battle info."""
import json


def assigned(owner):
    import moba
    sync = getattr(moba, '_local_hero_sync', None)
    if not sync or not sync.running:
        return None
    return next((p for p in sync.config['lineup'] if p.get('road') in (1, 2, 3, 4, 5)
                 and p['hero_id'] == getattr(owner, 'hero_id', None)
                 and p['camp'] == getattr(owner, 'camp', None)), None)


def enable():
    import moba
    import local_battle_sync
    from ai.AIComponent import AIComponent
    from ai.NewAIComponent import NewAIComponent
    if getattr(AIComponent, '_local_lanes_enabled', False):
        return
    original_init = AIComponent.init_hero_road
    def init_road(component, road=None):
        entry = assigned(component.owner)
        if road is None and entry:
            road = entry['road']
            component.owner._local_assigned_lane = entry['lane']
            component.owner._local_lane_ai_init = True
            print('[LOCAL_LANE_AI_INIT] ' + repr((entry['id'], entry['hero_id'], entry['camp'], road)))
        return original_init(component, road)
    AIComponent.init_hero_road = init_road
    # The default fallback counts only AI teammates, overlooking human positions.
    original_left = NewAIComponent.get_left_road_type
    def left(component):
        entry = assigned(component.owner)
        return entry['road'] if entry else original_left(component)
    NewAIComponent.get_left_road_type = left
    original_prepare = local_battle_sync.HeroSync.prepare
    def prepare(sync, avatar):
        original_prepare(sync, avatar)
        entries = {p['id']: p for p in sync.config['lineup']}
        for aid, eid in sync.avatar_ids.items():
            entry = entries[eid]
            if 'road' not in entry:
                continue
            info = moba.battle_infos['playerinfos'][aid]
            info.update(road=entry['road'], player_skill=entry.get('player_skill', 901))
            av = avatar.all_avatars.get(aid)
            if av:
                av.player_skill = entry.get('player_skill', 901)
    local_battle_sync.HeroSync.prepare = prepare
    AIComponent._local_lanes_enabled = True

    def audit():
        sync = getattr(moba, '_local_hero_sync', None)
        if sync and sync.running and sync.bound:
            rows = []
            for eid, entity in sync.entities.items():
                entry = assigned(entity)
                if entry:
                    pos = entity.position
                    rows.append(dict(id=eid, hero=entity.hero_id, camp=entity.camp,
                        lane=entry['lane'], expected_road=entry['road'], road=getattr(entity, 'road', None),
                        ai_init=bool(getattr(entity, '_local_lane_ai_init', False)),
                        ai=bool(entity.ai_control), position=list(pos)))
            with open(local_battle_sync.DOCS + '/local_lane_state.json', 'wb') as stream:
                stream.write(json.dumps(dict(match_id=sync.config['match_id'], host=sync.host, rows=rows)))
        moba.callback(3, audit)
    moba.callback(3, audit)
