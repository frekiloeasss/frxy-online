"""Create the two R40 SQLite databases without overwriting existing files."""
import sqlite3
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "local_server" / "data"


def initialize(target):
    target.mkdir(parents=True, exist_ok=True)
    scripts = {}
    for name in ("accounts", "network-diagnostics"):
        path = target / (name + ".sqlite3")
        if path.exists():
            raise FileExistsError(f"Database already exists: {path}")
        scripts[path] = (HERE / (name + ".sql")).read_text(encoding="utf8")

    created = []
    try:
        for path, script in scripts.items():
            path.touch(exist_ok=False)
            created.append(path)
            with closing(sqlite3.connect(path)) as db:
                db.executescript(script)
                if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise RuntimeError(f"Integrity check failed: {path}")
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    initialize(DATA)
    print("Created accounts.sqlite3 and network-diagnostics.sqlite3 in", DATA)
