"""Account-owned local role/assets and one-use gateway admission tickets."""
import hashlib
import json
import secrets
import sqlite3
import time
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT/'data/accounts.sqlite3'
CATALOG = json.loads((ROOT/'hero_catalog.json').read_text(encoding='utf8'))
HERO_IDS = {h['id'] for h in CATALOG}
# Recovered from the native 4.3.100 summoner-skill selection menu.
PLAYER_SKILL_IDS = frozenset((901, 904, 906, 908, 914, 915, 36001))
SKIN_CATALOG = json.loads((ROOT/'skin_catalog.json').read_text(encoding='utf8'))
SKINS = {s['item_id']: s for s in SKIN_CATALOG}
# Only ownership-bearing identifiers affect the one-time grant marker. Catalog
# presentation metadata may change without writing every account again.
ASSET_CATALOG_VERSION = hashlib.sha256(json.dumps({
    'heroes': sorted(HERO_IDS),
    'skins': sorted((item, skin['hero_id'], skin['fashion_id'])
                    for item, skin in SKINS.items()),
}, separators=(',', ':')).encode('utf8')).hexdigest()


class GameStore:
    def __init__(self, path=DEFAULT_DB):
        self.path = str(path)
        with self.connect() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS game_roles (
              user_id INTEGER PRIMARY KEY, num_id INTEGER UNIQUE NOT NULL,
              level INTEGER NOT NULL DEFAULT 1, display_hero INTEGER NOT NULL DEFAULT 19);
            CREATE TABLE IF NOT EXISTS owned_heroes (
              user_id INTEGER NOT NULL, hero_id INTEGER NOT NULL,
              PRIMARY KEY(user_id,hero_id));
            CREATE TABLE IF NOT EXISTS favorite_heroes (
              user_id INTEGER NOT NULL, hero_id INTEGER NOT NULL, position INTEGER NOT NULL,
              PRIMARY KEY(user_id,hero_id));
            CREATE TABLE IF NOT EXISTS owned_skins (
              user_id INTEGER NOT NULL, item_id INTEGER NOT NULL, hero_id INTEGER NOT NULL,
              fashion_id INTEGER NOT NULL, acquired INTEGER NOT NULL,
              PRIMARY KEY(user_id,item_id), UNIQUE(user_id,hero_id,fashion_id));
            CREATE TABLE IF NOT EXISTS equipped_skins (
              user_id INTEGER NOT NULL, hero_id INTEGER NOT NULL, fashion_id INTEGER NOT NULL,
              PRIMARY KEY(user_id,hero_id));
            CREATE TABLE IF NOT EXISTS local_player_skill_preferences (
              user_id INTEGER PRIMARY KEY, player_skill INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS game_tickets (
              digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
              session_digest TEXT NOT NULL, expires INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS gateway_presence (
              user_id INTEGER PRIMARY KEY, session_digest TEXT NOT NULL, last_seen INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS local_asset_unlock_policy (
              singleton INTEGER PRIMARY KEY CHECK(singleton=1),
              enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)));
            INSERT OR IGNORE INTO local_asset_unlock_policy(singleton,enabled) VALUES(1,0);
            CREATE TABLE IF NOT EXISTS local_asset_unlock_grants (
              user_id INTEGER PRIMARY KEY, catalog_version TEXT NOT NULL);
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def _apply_full_unlock(self, db, user_id):
        """Add this local catalog once per account; never replace user choices."""
        policy = db.execute('''SELECT p.enabled,g.catalog_version
            FROM local_asset_unlock_policy p
            LEFT JOIN local_asset_unlock_grants g ON g.user_id=?
            WHERE p.singleton=1''', (user_id,)).fetchone()
        if (not policy or not policy['enabled']
                or policy['catalog_version'] == ASSET_CATALOG_VERSION):
            return False
        db.executemany('INSERT OR IGNORE INTO owned_heroes VALUES(?,?)',
                       [(user_id, hero) for hero in sorted(HERO_IDS)])
        acquired = int(time.time())
        db.executemany('INSERT OR IGNORE INTO owned_skins VALUES(?,?,?,?,?)',
                       [(user_id, item, skin['hero_id'], skin['fashion_id'], acquired)
                        for item, skin in sorted(SKINS.items())])
        db.execute('''INSERT INTO local_asset_unlock_grants VALUES(?,?)
            ON CONFLICT(user_id) DO UPDATE SET catalog_version=excluded.catalog_version''',
                   (user_id, ASSET_CATALOG_VERSION))
        return True

    def full_unlock_policy(self):
        with self.connect() as db:
            row = db.execute('''SELECT enabled FROM local_asset_unlock_policy
                WHERE singleton=1''').fetchone()
            return {'enabled': bool(row and row['enabled']),
                    'catalog_version': ASSET_CATALOG_VERSION}

    def enable_full_unlock(self, enabled=True):
        """Explicit local operator action. Disabling never revokes granted assets."""
        if type(enabled) is not bool:
            raise ValueError('全解锁开关必须是布尔值')
        with self.connect() as db:
            db.execute('''UPDATE local_asset_unlock_policy SET enabled=?
                WHERE singleton=1''', (int(enabled),))
            if enabled:
                # Accounts without a role are granted when first created by role().
                users = [row[0] for row in db.execute('SELECT user_id FROM game_roles')]
                for user_id in users:
                    self._apply_full_unlock(db, user_id)
        return self.full_unlock_policy()

    def role(self, user_id):
        with self.connect() as db:
            account = db.execute('SELECT nickname FROM profiles WHERE user_id=?',(user_id,)).fetchone()
            if account is None:
                raise ValueError('unknown account')
            inserted = db.execute('INSERT OR IGNORE INTO game_roles(user_id,num_id) VALUES(?,?)',
                                  (user_id,10000+user_id)).rowcount
            if inserted:
                db.executemany('INSERT INTO owned_heroes VALUES(?,?)',[(user_id,h) for h in (19,35,40)])
            # These native Illya forms have no mall entry. Existing Illya owners
            # need their own selectable hero IDs as well as the base character.
            if db.execute('SELECT 1 FROM owned_heroes WHERE user_id=? AND hero_id=144',
                          (user_id,)).fetchone():
                db.executemany('INSERT OR IGNORE INTO owned_heroes VALUES(?,?)',
                               [(user_id,147),(user_id,148)])
            self._apply_full_unlock(db, user_id)
            row = dict(db.execute('SELECT * FROM game_roles WHERE user_id=?',(user_id,)).fetchone())
            row['nickname'] = account['nickname']
            preference = db.execute('SELECT player_skill FROM local_player_skill_preferences WHERE user_id=?',
                                    (user_id,)).fetchone()
            row['player_skill'] = preference['player_skill'] if preference and preference['player_skill'] in PLAYER_SKILL_IDS else 901
            row['heroes'] = [r[0] for r in db.execute('SELECT hero_id FROM owned_heroes WHERE user_id=? ORDER BY hero_id',(user_id,))]
            row['favorites'] = [r[0] for r in db.execute('SELECT hero_id FROM favorite_heroes WHERE user_id=? ORDER BY position',(user_id,))] or [row['display_hero']]
            row['skins'] = [dict(r) for r in db.execute('SELECT item_id,hero_id,fashion_id,acquired FROM owned_skins WHERE user_id=? ORDER BY hero_id,fashion_id',(user_id,))]
            row['equipped_skins'] = {r['hero_id']:r['fashion_id'] for r in db.execute('SELECT hero_id,fashion_id FROM equipped_skins WHERE user_id=?',(user_id,))}
            return row

    def save_player_skill(self, user_id, player_skill):
        if type(player_skill) is not int or player_skill not in PLAYER_SKILL_IDS:
            raise ValueError('请选择当前版本有效的召唤师技能')
        self.role(user_id)
        with self.connect() as db:
            db.execute('INSERT INTO local_player_skill_preferences VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET player_skill=excluded.player_skill',
                       (user_id, player_skill))
        return self.role(user_id)

    def grant_skins(self, user_id, item_ids):
        role = self.role(user_id)
        if (not isinstance(item_ids,list) or not item_ids or len(item_ids)>len(SKINS)
                or any(type(item) is not int or item not in SKINS for item in item_ids)
                or len(set(item_ids)) != len(item_ids)):
            raise ValueError('只能导入当前版本皮肤目录中的有效条目，且不能重复')
        if any(SKINS[item]['hero_id'] not in role['heroes'] for item in item_ids):
            raise ValueError('请先拥有皮肤对应的英雄')
        with self.connect() as db:
            db.executemany('INSERT OR IGNORE INTO owned_skins VALUES(?,?,?,?,?)',
                [(user_id,item,SKINS[item]['hero_id'],SKINS[item]['fashion_id'],int(time.time())) for item in item_ids])
        return self.role(user_id)

    def select_skin(self, user_id, hero_id, fashion_id):
        role = self.role(user_id)
        if type(hero_id) is not int or hero_id not in role['heroes'] or type(fashion_id) is not int:
            raise ValueError('请选择已拥有的英雄和皮肤')
        if fashion_id and not any(s['hero_id']==hero_id and s['fashion_id']==fashion_id for s in role['skins']):
            raise ValueError('该皮肤尚未导入本地账号')
        with self.connect() as db:
            if fashion_id:
                db.execute('INSERT OR REPLACE INTO equipped_skins VALUES(?,?,?)',(user_id,hero_id,fashion_id))
            else:
                db.execute('DELETE FROM equipped_skins WHERE user_id=? AND hero_id=?',(user_id,hero_id))
        return self.role(user_id)

    def skin_properties(self, user_id):
        role = self.role(user_id)
        fashions, acquired = {}, {}
        for skin in role['skins']:
            # BSON dictionary keys are strings; the client restores numeric keys.
            hero = str(skin['hero_id'])
            # Unspecified CustomMapType values accept nested maps, not Python lists.
            fashions.setdefault(hero,{})[str(skin['fashion_id'])] = 1
            acquired.setdefault(hero,{})[str(skin['fashion_id'])] = skin['acquired']
        return {'fashions': fashions, 'hero_fashion_acquire_time': acquired,
                'hero_dress_map': {str(h):{'dress_fashion':f} for h,f in role['equipped_skins'].items()},
                'hero_show_fashion_id': role['equipped_skins'].get(role['display_hero'],0)}

    def save_favorites(self, user_id, heroes):
        role = self.role(user_id)
        if (not isinstance(heroes, list) or not 1 <= len(heroes) <= 5 or
                any(type(h) is not int or h not in role['heroes'] for h in heroes) or len(set(heroes)) != len(heroes)):
            raise ValueError('收藏列表必须包含 1 至 5 个已拥有英雄')
        with self.connect() as db:
            db.execute('DELETE FROM favorite_heroes WHERE user_id=?', (user_id,))
            db.executemany('INSERT INTO favorite_heroes VALUES(?,?,?)', [(user_id,h,i) for i,h in enumerate(heroes)])
            db.execute('UPDATE game_roles SET display_hero=? WHERE user_id=?', (heroes[0],user_id))
        return self.role(user_id)

    def select_hero(self, user_id, hero):
        role = self.role(user_id)
        if type(hero) is not int or hero not in role['heroes']:
            raise ValueError('展示英雄必须已拥有')
        with self.connect() as db:
            db.execute('UPDATE game_roles SET display_hero=? WHERE user_id=?', (hero,user_id))
        return self.role(user_id)

    def grant_heroes(self, user_id, heroes):
        if (not isinstance(heroes,list) or not heroes
                or any(type(h) is not int or h not in HERO_IDS for h in heroes)
                or len(set(heroes)) != len(heroes)):
            raise ValueError('请选择有效且不重复的英雄')
        self.role(user_id)
        with self.connect() as db:
            db.executemany('INSERT OR IGNORE INTO owned_heroes VALUES(?,?)',
                           [(user_id,h) for h in heroes])
        return self.role(user_id)

    def save_heroes(self,user_id,heroes,display):
        if (not isinstance(heroes,list) or not 1<=len(heroes)<=len(HERO_IDS)
            or any(type(h) is not int or h not in HERO_IDS for h in heroes)
            or len(set(heroes))!=len(heroes) or type(display) is not int or display not in heroes):
            raise ValueError('请选择有效英雄，展示英雄必须已拥有')
        self.role(user_id)
        with self.connect() as db:
            db.execute('DELETE FROM owned_heroes WHERE user_id=?',(user_id,))
            db.executemany('INSERT INTO owned_heroes VALUES(?,?)',[(user_id,h) for h in heroes])
            db.execute('UPDATE game_roles SET display_hero=? WHERE user_id=?',(display,user_id))
            # The existing account editor replaces heroes. Re-grant locally when
            # full ownership was explicitly enabled, without changing its display.
            db.execute('DELETE FROM local_asset_unlock_grants WHERE user_id=?',(user_id,))
            self._apply_full_unlock(db, user_id)
            db.execute('DELETE FROM favorite_heroes WHERE user_id=? AND hero_id NOT IN (SELECT hero_id FROM owned_heroes WHERE user_id=?)',(user_id,user_id))

    def issue_ticket(self,user_id,session_token):
        digest=hashlib.sha256(session_token.encode()).hexdigest()
        ticket=secrets.token_urlsafe(24)
        with self.connect() as db:
            if not db.execute('SELECT 1 FROM sessions WHERE digest=? AND user_id=? AND expires>?',
                              (digest,user_id,int(time.time()))).fetchone():
                raise ValueError('expired session')
            db.execute('DELETE FROM game_tickets WHERE expires<=?',(int(time.time()),))
            db.execute('INSERT INTO game_tickets VALUES(?,?,?,?)',
                       (hashlib.sha256(ticket.encode()).hexdigest(),user_id,digest,int(time.time())+120))
        return ticket

    def consume_ticket(self,ticket):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            digest=hashlib.sha256(ticket).hexdigest()
            row=db.execute('''SELECT t.user_id,t.session_digest FROM game_tickets t
                JOIN sessions s ON t.session_digest=s.digest AND t.user_id=s.user_id
                WHERE t.digest=? AND t.expires>? AND s.expires>?''',
                (digest,int(time.time()),int(time.time()))).fetchone()
            db.execute('DELETE FROM game_tickets WHERE digest=?',(digest,))
            if row is None:
                raise ValueError('invalid or expired game ticket')
            return dict(row)

    def session_valid(self,identity):
        with self.connect() as db:
            return bool(db.execute('SELECT 1 FROM sessions WHERE digest=? AND user_id=? AND expires>?',
                (identity['session_digest'],identity['user_id'],int(time.time()))).fetchone())

    def properties(self,user_id):
        role=self.role(user_id)
        return {'name':role['nickname'].encode('utf8'),'num_id':role['num_id'],'level':role['level'],
                'current_tutorial_step':[199,0],'herolist':role['heroes'],
                'favor_hero_list':role['favorites'],'hero_show_id':role['display_hero'],
                **self.skin_properties(user_id)}

    def presence(self, identity, connected=True):
        with self.connect() as db:
            db.execute('INSERT OR REPLACE INTO gateway_presence VALUES(?,?,?)',
                (identity['user_id'],identity['session_digest'],int(time.time()) if connected else 0))

    def connected(self):
        with self.connect() as db:
            return bool(db.execute('''SELECT 1 FROM gateway_presence p JOIN sessions s
                ON p.session_digest=s.digest AND p.user_id=s.user_id
                WHERE p.last_seen>? AND s.expires>? LIMIT 1''',
                (int(time.time())-30,int(time.time()))).fetchone())
