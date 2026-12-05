from werkzeug.security import generate_password_hash
from app.database.connection import get_db_connection

def create_tables():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'student'
        )
    """)
    
    # Ajouter sara et adam par défaut s'ils n'existent pas encore
    demo_users = [
        ("sara", generate_password_hash("1234")),
        ("adam", generate_password_hash("1234"))
    ]
    conn.executemany(
        "INSERT OR IGNORE INTO users (username, password_hash) VALUES (?, ?)",
        demo_users
    )
    conn.commit()
    conn.close()

if __name__ == "__main__":
    create_tables()
    print("EduKids database created successfully!")