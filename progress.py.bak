"""Étoiles et série de jours, enregistrées dans la base SQLite."""
from datetime import date, timedelta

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