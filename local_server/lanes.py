"""Server-authoritative positions and native AI-compatible bot pools."""
import json
from pathlib import Path

LANES = ('top', 'mid', 'bottom', 'jungle', 'support')
ROAD = dict(zip(LANES, range(1, 6)))
CATALOG = json.loads(Path(__file__).with_name('lane_catalog.json').read_text('utf8'))


def recommended(hero):
    return LANES[CATALOG.get(str(hero), {}).get('road', 2) - 1]


def complete_team(players, camp):
    occupied = {p['lane'] for p in players if p.get('lane') in LANES}
    for p in players:
        if p.get('lane') not in LANES:
            preferred = recommended(p['hero_id'])
            p['lane'] = preferred if preferred not in occupied else next(l for l in LANES if l not in occupied)
            occupied.add(p['lane'])
    used = {p['hero_id'] for p in players}
    for lane in LANES:
        if lane in occupied:
            continue
        pool = sorted(int(h) for h, v in CATALOG.items()
                      if v['bot'] and v['tree'] and v['road'] == ROAD[lane] and int(h) not in used)
        if not pool:
            raise ValueError('No compatible AI for lane ' + lane)
        hero = pool[0]
        used.add(hero)
        players.append(dict(camp=camp, hero_id=hero, nickname='AI%d' % hero, user_id=0, lane=lane))
    for p in players:
        p['road'] = ROAD[p['lane']]
        # Jungle bots keep the native jungle summoner skill; humans keep their control skill.
        p['player_skill'] = CATALOG.get(str(p['hero_id']), {}).get('skill', 901) if not p['user_id'] else p.get('player_skill', 901)
    return players
