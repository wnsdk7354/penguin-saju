"""SQLite 저장소.

개인정보 원칙
- 이름·생년월일·출생 시간 같은 출생 정보는 서버에 저장하지 않는다. 입력은 방문자 브라우저에만 남는다.
- AI 풀이는 비용을 아끼려고 '출생 정보의 해시 + 주제 + 날짜'를 키로 30일 동안 캐시한다. 해시로는 출생 정보를 되돌릴 수 없도록
  이름을 빼고 서버 비밀값(HASH_SALT)을 섞는다.
- 방문 통계는 IP 대신 '날짜별로 바뀌는 해시'만 남긴다 (같은 날 같은 사람 판별용). 400일이 지나면 지운다.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import pathlib
import sqlite3
import threading
import time

import config

_lock = threading.Lock()
_conn: sqlite3.Connection | None = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS ai_cache (
  key TEXT PRIMARY KEY, topic TEXT NOT NULL, model TEXT NOT NULL, text TEXT NOT NULL, created INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY, day TEXT NOT NULL, ts INTEGER NOT NULL, kind TEXT NOT NULL,
  path TEXT, visitor TEXT, ref TEXT, device TEXT
);
CREATE INDEX IF NOT EXISTS events_day ON events(day, kind);
CREATE TABLE IF NOT EXISTS ai_usage (
  day TEXT NOT NULL, visitor TEXT NOT NULL, n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(day, visitor)
);
"""


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        pathlib.Path(config.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(config.DB_PATH, check_same_thread=False, isolation_level=None)
        c.execute('PRAGMA journal_mode=WAL')
        c.executescript(SCHEMA)
        _conn = c
    return _conn


def today_kst() -> str:
    return (dt.datetime.utcnow() + dt.timedelta(hours=9)).date().isoformat()


def visitor_hash(ip: str, ua: str) -> str:
    """하루 단위로 바뀌는 방문자 식별값 (IP는 저장하지 않는다)."""
    raw = f'{today_kst()}|{ip}|{ua[:120]}|{config.HASH_SALT}'
    return hashlib.sha256(raw.encode()).hexdigest()[:20]


def salted(key: str) -> str:
    return hashlib.sha256(f'{key}|{config.HASH_SALT}'.encode()).hexdigest()


# ---------- AI 캐시 ----------
def cache_get(key: str, max_age_days: int = 30) -> str | None:
    with _lock:
        row = conn().execute('SELECT text, created FROM ai_cache WHERE key=?', (key,)).fetchone()
    if row and time.time() - row[1] < max_age_days * 86400:
        return row[0]
    return None


def cache_put(key: str, topic: str, model: str, text: str):
    with _lock:
        conn().execute('INSERT OR REPLACE INTO ai_cache(key, topic, model, text, created) VALUES (?,?,?,?,?)',
                       (key, topic, model, text, int(time.time())))


# ---------- AI 사용량 제한 ----------
def ai_allow(visitor: str) -> tuple[bool, str]:
    """방문자별 하루 한도와 사이트 전체 하루 한도를 확인하고, 허용되면 1을 더한다."""
    day = today_kst()
    with _lock:
        c = conn()
        total = c.execute('SELECT COALESCE(SUM(n),0) FROM ai_usage WHERE day=?', (day,)).fetchone()[0]
        if total >= config.AI_DAILY_BUDGET:
            return False, 'site'
        row = c.execute('SELECT n FROM ai_usage WHERE day=? AND visitor=?', (day, visitor)).fetchone()
        if row and row[0] >= config.AI_DAILY_LIMIT:
            return False, 'visitor'
        c.execute('INSERT INTO ai_usage(day, visitor, n) VALUES (?,?,1) ON CONFLICT(day, visitor) DO UPDATE SET n=n+1',
                  (day, visitor))
    return True, ''


def ai_refund(visitor: str):
    """AI 호출이 실패했을 때 한도를 되돌린다."""
    with _lock:
        conn().execute('UPDATE ai_usage SET n=MAX(n-1,0) WHERE day=? AND visitor=?', (today_kst(), visitor))


# ---------- 방문 통계 ----------
def log_event(kind: str, path: str = '', visitor: str = '', ref: str = '', device: str = ''):
    with _lock:
        conn().execute('INSERT INTO events(day, ts, kind, path, visitor, ref, device) VALUES (?,?,?,?,?,?,?)',
                       (today_kst(), int(time.time()), kind, path[:200], visitor, ref[:200], device))


def stats(days: int = 30) -> dict:
    since = ((dt.datetime.utcnow() + dt.timedelta(hours=9)).date() - dt.timedelta(days=days - 1)).isoformat()
    with _lock:
        c = conn()
        daily = c.execute("""SELECT day,
              SUM(kind='pv'), COUNT(DISTINCT CASE WHEN kind='pv' THEN visitor END),
              SUM(kind='saju'), SUM(kind='gunghap'), SUM(kind='ai'), SUM(kind='ai_cached')
            FROM events WHERE day>=? GROUP BY day ORDER BY day""", (since,)).fetchall()
        pages = c.execute("""SELECT path, COUNT(*) FROM events WHERE day>=? AND kind='pv'
            GROUP BY path ORDER BY 2 DESC LIMIT 20""", (since,)).fetchall()
        refs = c.execute("""SELECT ref, COUNT(*) FROM events WHERE day>=? AND kind='pv' AND ref!=''
            GROUP BY ref ORDER BY 2 DESC LIMIT 15""", (since,)).fetchall()
        topics = c.execute("""SELECT path, COUNT(*) FROM events WHERE day>=? AND kind IN ('ai','ai_cached')
            GROUP BY path ORDER BY 2 DESC""", (since,)).fetchall()
        devices = c.execute("""SELECT device, COUNT(DISTINCT visitor) FROM events WHERE day>=? AND kind='pv'
            GROUP BY device""", (since,)).fetchall()
    return {'daily': [dict(zip(['day', 'pv', 'visitors', 'saju', 'gunghap', 'ai', 'aiCached'], r)) for r in daily],
            'pages': pages, 'refs': refs, 'topics': topics, 'devices': devices}


def cleanup():
    now = int(time.time())
    with _lock:
        c = conn()
        c.execute('DELETE FROM ai_cache WHERE created < ?', (now - 30 * 86400,))
        c.execute('DELETE FROM events WHERE ts < ?', (now - 400 * 86400,))
        old = (dt.date.today() - dt.timedelta(days=3)).isoformat()
        c.execute('DELETE FROM ai_usage WHERE day < ?', (old,))
