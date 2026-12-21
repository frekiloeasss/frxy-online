-- FRXY R40 | SQLite | accounts.sqlite3

-- Initialize an empty database. No account or network event data.

BEGIN TRANSACTION;

CREATE TABLE accounts (
    id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
    salt TEXT NOT NULL, password_hash TEXT NOT NULL, created INTEGER NOT NULL);

CREATE TABLE equipped_skins (
    user_id INTEGER NOT NULL, hero_id INTEGER NOT NULL, fashion_id INTEGER NOT NULL,
    PRIMARY KEY(user_id,hero_id));

CREATE TABLE favorite_heroes (
    user_id INTEGER NOT NULL, hero_id INTEGER NOT NULL, position INTEGER NOT NULL,
    PRIMARY KEY(user_id,hero_id));

CREATE TABLE game_roles (
    user_id INTEGER PRIMARY KEY, num_id INTEGER UNIQUE NOT NULL,
    level INTEGER NOT NULL DEFAULT 1, display_hero INTEGER NOT NULL DEFAULT 19);

CREATE TABLE game_tickets (
    digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
    session_digest TEXT NOT NULL, expires INTEGER NOT NULL);

CREATE TABLE gateway_presence (
    user_id INTEGER PRIMARY KEY, session_digest TEXT NOT NULL, last_seen INTEGER NOT NULL);

CREATE TABLE local_asset_unlock_grants (
    user_id INTEGER PRIMARY KEY, catalog_version TEXT NOT NULL);

CREATE TABLE local_asset_unlock_policy (
    singleton INTEGER PRIMARY KEY CHECK(singleton=1),
    enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)));

CREATE TABLE local_player_skill_preferences (
    user_id INTEGER PRIMARY KEY, player_skill INTEGER NOT NULL);

CREATE TABLE owned_heroes (
    user_id INTEGER NOT NULL, hero_id INTEGER NOT NULL,
    PRIMARY KEY(user_id,hero_id));

CREATE TABLE owned_skins (
    user_id INTEGER NOT NULL, item_id INTEGER NOT NULL, hero_id INTEGER NOT NULL,
    fashion_id INTEGER NOT NULL, acquired INTEGER NOT NULL,
    PRIMARY KEY(user_id,item_id), UNIQUE(user_id,hero_id,fashion_id));

CREATE TABLE profiles (
    user_id INTEGER PRIMARY KEY, nickname TEXT NOT NULL);

CREATE TABLE sessions (
    digest TEXT PRIMARY KEY, user_id INTEGER NOT NULL, expires INTEGER NOT NULL);

INSERT INTO local_asset_unlock_policy (singleton, enabled) VALUES (1, 1);

COMMIT;
