-- FRXY R40 | SQLite | network-diagnostics.sqlite3

-- Initialize an empty database. No account or network event data.

BEGIN TRANSACTION;

CREATE TABLE network_events (
    id INTEGER PRIMARY KEY, server_time REAL NOT NULL, user_id INTEGER,
    match_id TEXT, device_id TEXT, source_ip TEXT, source_port INTEGER,
    kind TEXT NOT NULL, details TEXT NOT NULL);

CREATE INDEX network_match ON network_events(match_id,user_id);

CREATE INDEX network_time ON network_events(server_time);

COMMIT;
