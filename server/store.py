"""SQLite: actions, saves, impressions and exercise screens. Parameterised SQL only."""
import json
import sqlite3
import threading
import time

from . import settings as S

SCHEMA = """
CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY AUTOINCREMENT, visitor TEXT NOT NULL,
    at REAL NOT NULL, kind TEXT NOT NULL, payload TEXT NOT NULL, undone INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS actions_v ON actions(visitor, undone, id);
CREATE TABLE IF NOT EXISTS saves(visitor TEXT NOT NULL, piece TEXT NOT NULL, at REAL NOT NULL,
    PRIMARY KEY(visitor, piece));
CREATE TABLE IF NOT EXISTS impressions(visitor TEXT NOT NULL, feed TEXT NOT NULL, piece TEXT NOT NULL,
    place INTEGER NOT NULL, slot TEXT NOT NULL, at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS impressions_v ON impressions(visitor, feed);
CREATE TABLE IF NOT EXISTS exercises(visitor TEXT NOT NULL, session TEXT NOT NULL, step INTEGER NOT NULL,
    shown TEXT NOT NULL, PRIMARY KEY(visitor, session, step));
"""


class Store:
    def __init__(self, path=S.DB):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False, timeout=10)
        self._lock = threading.Lock()
        with self._lock, self._db:
            self._db.executescript(SCHEMA)

    def _query(self, sql, args=()):
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    def _write(self, sql, args=()):
        with self._lock, self._db:
            return self._db.execute(sql, args).rowcount

    def add_action(self, visitor, kind, payload):
        self._write("INSERT INTO actions(visitor, at, kind, payload) VALUES (?,?,?,?)",
                    (visitor, time.time(), kind, json.dumps(payload)))

    def actions(self, visitor):
        """(ids, [(kind, payload)]) of the actions that have not been undone, in order."""
        rows = self._query("SELECT id, kind, payload FROM actions WHERE visitor=? AND undone=0 ORDER BY id",
                           (visitor,))
        return tuple(r[0] for r in rows), [(r[1], json.loads(r[2])) for r in rows]

    def undo(self, visitor):
        return self._write("UPDATE actions SET undone=1 WHERE id=(SELECT id FROM actions "
                           "WHERE visitor=? AND undone=0 ORDER BY id DESC LIMIT 1)", (visitor,)) > 0

    def saves(self, visitor):
        return [r[0] for r in self._query("SELECT piece FROM saves WHERE visitor=? ORDER BY at DESC", (visitor,))]

    def save(self, visitor, piece):
        self._write("INSERT OR IGNORE INTO saves(visitor, piece, at) VALUES (?,?,?)",
                    (visitor, piece, time.time()))

    def unsave(self, visitor, piece):
        self._write("DELETE FROM saves WHERE visitor=? AND piece=?", (visitor, piece))

    def shown(self, visitor, feed=None):
        if feed is None:
            return [r[0] for r in self._query("SELECT DISTINCT piece FROM impressions WHERE visitor=?", (visitor,))]
        return [r[0] for r in self._query("SELECT piece FROM impressions WHERE visitor=? AND feed=?",
                                          (visitor, feed))]

    def add_impressions(self, visitor, feed, start, pieces_slots):
        now = time.time()
        with self._lock, self._db:
            self._db.executemany("INSERT INTO impressions(visitor, feed, piece, place, slot, at) VALUES (?,?,?,?,?,?)",
                                 [(visitor, feed, p, start + k, slot, now)
                                  for k, (p, slot) in enumerate(pieces_slots)])

    def set_grid(self, visitor, session, step, shown):
        self._write("INSERT OR REPLACE INTO exercises(visitor, session, step, shown) VALUES (?,?,?,?)",
                    (visitor, session, step, json.dumps(shown)))

    def grids(self, visitor, session):
        """[(step, shown ids)] of one exercise session."""
        rows = self._query("SELECT step, shown FROM exercises WHERE visitor=? AND session=? ORDER BY step",
                           (visitor, session))
        return [(r[0], json.loads(r[1])) for r in rows]

    def ever_shown(self, visitor):
        """Ids shown in any exercise so far."""
        rows = self._query("SELECT shown FROM exercises WHERE visitor=?", (visitor,))
        return [p for r in rows for p in json.loads(r[0])]

    def reset(self, visitor):
        for table in ("actions", "saves", "impressions", "exercises"):
            self._write(f"DELETE FROM {table} WHERE visitor=?", (visitor,))  # table names are fixed above
