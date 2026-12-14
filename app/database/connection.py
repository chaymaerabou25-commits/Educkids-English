import sqlite3
import os

if os.getenv("VERCEL"):
    DATABASE = os.getenv("DATABASE_PATH", "/tmp/edukids.db")
else:
    DATABASE = os.getenv("DATABASE_PATH", "edukids.db")

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn