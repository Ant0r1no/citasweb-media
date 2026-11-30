"""SQLite con migraciones que solo añaden (nunca borran ni renombran)."""
import json
import sqlite3
import time
from contextlib import contextmanager

from . import config

MIGRACIONES = [
    # 1
    """
    CREATE TABLE IF NOT EXISTS ajustes (clave TEXT PRIMARY KEY, valor TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS intentos (ip TEXT NOT NULL, ts REAL NOT NULL);
    CREATE INDEX IF NOT EXISTS intentos_ip ON intentos (ip, ts);
    CREATE TABLE IF NOT EXISTS cache (clave TEXT PRIMARY KEY, valor TEXT NOT NULL, etag TEXT, ts REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS actividad (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL,
        tipo TEXT NOT NULL, texto TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS subidas (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL,
        carpeta TEXT NOT NULL, tipo TEXT NOT NULL, nota TEXT NOT NULL, archivos TEXT NOT NULL,
        estado TEXT NOT NULL DEFAULT 'en cola', error TEXT);
    CREATE TABLE IF NOT EXISTS lanzamientos (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL,
        motivo TEXT NOT NULL, ok INTEGER NOT NULL, detalle TEXT);
    """,
    # 2 (1.1.0): cuentas ya seguidas desde la lista diaria
    """
    CREATE TABLE IF NOT EXISTS seguidos (url TEXT PRIMARY KEY, ts REAL NOT NULL);
    """,
    # 3 (1.1.0): datos extra de cada entrada del buzón (días, fecha de inicio, redes)
    "ALTER TABLE subidas ADD COLUMN extra TEXT NOT NULL DEFAULT '{}';",
    # 4 (1.2): avisos ya enviados por Telegram, para no repetirlos
    "CREATE TABLE IF NOT EXISTS avisos_enviados (clave TEXT PRIMARY KEY, ts REAL NOT NULL);",
]


def connect():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(config.DB_PATH), timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=15000")
    return con


@contextmanager
def conn():
    con = connect()
    try:
        yield con
        con.commit()
    finally:
        con.close()


def migrar():
    with conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS version_bd (n INTEGER NOT NULL)")
        row = c.execute("SELECT n FROM version_bd").fetchone()
        n = row["n"] if row else 0
        if not row:
            c.execute("INSERT INTO version_bd (n) VALUES (0)")
        for i, sql in enumerate(MIGRACIONES[n:], start=n + 1):
            c.executescript(sql)
            c.execute("UPDATE version_bd SET n = ?", (i,))


def ok():
    try:
        with conn() as c:
            c.execute("SELECT 1 FROM ajustes LIMIT 1").fetchall()
        return True
    except Exception:
        return False


def ajuste(clave, defecto=None):
    with conn() as c:
        r = c.execute("SELECT valor FROM ajustes WHERE clave = ?", (clave,)).fetchone()
    return r["valor"] if r else defecto


def poner_ajuste(clave, valor):
    with conn() as c:
        c.execute("INSERT INTO ajustes (clave, valor) VALUES (?, ?) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
                  (clave, valor))


def cache_get(clave):
    with conn() as c:
        r = c.execute("SELECT valor, etag, ts FROM cache WHERE clave = ?", (clave,)).fetchone()
    if not r:
        return None, None, 0
    return json.loads(r["valor"]), r["etag"], r["ts"]


def cache_put(clave, valor, etag=None):
    with conn() as c:
        c.execute("INSERT INTO cache (clave, valor, etag, ts) VALUES (?, ?, ?, ?) ON CONFLICT(clave) DO UPDATE SET "
                  "valor = excluded.valor, etag = excluded.etag, ts = excluded.ts",
                  (clave, json.dumps(valor, ensure_ascii=False), etag, time.time()))


def actividad(tipo, texto):
    with conn() as c:
        c.execute("INSERT INTO actividad (ts, tipo, texto) VALUES (?, ?, ?)", (time.time(), tipo, texto))
        c.execute("DELETE FROM actividad WHERE id NOT IN (SELECT id FROM actividad ORDER BY id DESC LIMIT 500)")


def ultimas_actividades(n=15):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM actividad ORDER BY id DESC LIMIT ?", (n,))]
