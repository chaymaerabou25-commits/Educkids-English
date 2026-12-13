"""Étoiles et série de jours, enregistrées dans la base SQLite."""
from datetime import date, timedelta
from contextlib import closing

from app.database.connection import get_db_connection


def _connect():
    conn = get_db_connection()
    conn.execute("""CREATE TABLE IF NOT EXISTS answers (
        username TEXT, story TEXT, number INTEGER, correct INTEGER, day TEXT,
        UNIQUE(username, story, number))""")
    return conn


def save_answer(username, story, number, correct):
    """Seule la première réponse à une question compte."""
    conn = _connect()
    with conn:
        conn.execute("INSERT OR IGNORE INTO answers VALUES (?, ?, ?, ?, ?)",
                     (username, story, number, int(correct), date.today().isoformat()))
    conn.close()


def grammar_scores(username):
    with closing(_connect()) as conn:
        rows = conn.execute("""
            SELECT substr(story, 9) AS slug, count(*) AS stars FROM answers
            WHERE username = ? AND story LIKE 'grammar:%' GROUP BY story
        """, (username,))
        return {row["slug"]: row["stars"] for row in rows}


def save_grammar_score(username, slug, stars):
    # One row per earned star. Replays only add newly earned stars.
    story = "grammar:" + slug
    with closing(_connect()) as conn, conn:
        conn.executemany("INSERT OR IGNORE INTO answers VALUES (?, ?, ?, 1, ?)",
                         [(username, story, i, date.today().isoformat())
                          for i in range(1, stars + 1)])
        return conn.execute("SELECT count(*) FROM answers WHERE username=? AND story=?",
                            (username, story)).fetchone()[0]


def get_stats(username):
    conn = _connect()
    rows = conn.execute("SELECT correct, day FROM answers WHERE username = ?", (username,)).fetchall()
    conn.close()
    days = {r["day"] for r in rows}
    day = date.today()
    if day.isoformat() not in days:
        day -= timedelta(days=1)  # la série reste visible jusqu'à ce soir
    streak = 0
    while day.isoformat() in days:
        streak += 1
        day -= timedelta(days=1)
    return {"stars": sum(r["correct"] for r in rows), "streak": streak}
