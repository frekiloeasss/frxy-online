# coding: utf-8
"""Offline role and cosmetics stored beside the phone-owned nickname."""
import local_player_profile as profile
from local_offline_catalog import HEROES, SKINS

HERO_IDS = set(row['id'] for row in HEROES)
SKIN_IDS = dict(((row['hero_id'], row['fashion_id']), row) for row in SKINS)


class Assets(object):
    def __init__(self, path=profile.PATH):
        self.store = profile.Store(path)

    def ensure(self):
        value = self.store.ensure()
        if 'offline_assets' not in value:
            value['offline_assets'] = dict(display_hero=19, favorites=[19], equipped_skins={}, level=1)
            self.store.write(value)
        return value

    def role(self):
        value = self.ensure()
        saved = value['offline_assets']
        display = saved.get('display_hero', 19)
        if display not in HERO_IDS:
            display = 19
        favorites = [h for h in saved.get('favorites', [display]) if h in HERO_IDS][:5] or [display]
        worn = {}
        for hero, fashion in saved.get('equipped_skins', {}).items():
            try:
                hero, fashion = int(hero), int(fashion)
            except (TypeError, ValueError):
                continue
            if (hero, fashion) in SKIN_IDS:
                worn[hero] = fashion
        number = int(value['player_id'][:7], 16) + 10000
        return dict(user_id=number, num_id=number, player_id=value['player_id'], nickname=value['nickname'],
                    level=1, display_hero=display, favorites=favorites, heroes=sorted(HERO_IDS),
                    skins=SKINS, equipped_skins=worn)

    def update(self, **changes):
        value = self.ensure()
        value['offline_assets'].update(changes)
        self.store.write(value)
        return self.role()

    def select_hero(self, hero):
        if type(hero) is not int or hero not in HERO_IDS:
            raise ValueError('invalid hero')
        return self.update(display_hero=hero)

    def favorites(self, heroes):
        if (not isinstance(heroes, list) or not 1 <= len(heroes) <= 5 or len(set(heroes)) != len(heroes)
                or any(type(h) is not int or h not in HERO_IDS for h in heroes)):
            raise ValueError('invalid favorites')
        return self.update(favorites=heroes, display_hero=heroes[0])

    def wear(self, hero, fashion):
        if type(hero) is not int or type(fashion) is not int or hero not in HERO_IDS:
            raise ValueError('invalid skin')
        if fashion and (hero, fashion) not in SKIN_IDS:
            raise ValueError('skin belongs to a different hero')
        value = self.ensure()
        worn = value['offline_assets']['equipped_skins']
        if fashion:
            worn[str(hero)] = fashion
        else:
            worn.pop(str(hero), None)
        self.store.write(value)
        return self.skin_properties()

    def skin_properties(self):
        role = self.role()
        fashions, acquired = {}, {}
        for row in SKINS:
            hero, fashion = str(row['hero_id']), str(row['fashion_id'])
            fashions.setdefault(hero, {})[fashion] = 1
            acquired.setdefault(hero, {})[fashion] = 1
        return dict(fashions=fashions, hero_fashion_acquire_time=acquired,
                    hero_dress_map=dict((str(h), dict(dress_fashion=f)) for h, f in role['equipped_skins'].items()),
                    hero_show_fashion_id=role['equipped_skins'].get(role['display_hero'], 0))

    def properties(self):
        role = self.role()
        value = dict(name=role['nickname'].encode('utf8'), num_id=role['num_id'], level=role['level'],
                     current_tutorial_step=[199, 0], herolist=role['heroes'],
                     favor_hero_list=role['favorites'], hero_show_id=role['display_hero'])
        value.update(self.skin_properties())
        return value
