import sqlite3

DB_NAME = "exam_seating.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Students table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            roll TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            dept TEXT,
            exam TEXT
        )
    """)

    # Halls table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS halls (
            hall_name TEXT PRIMARY KEY,
            benches TEXT NOT NULL
        )
    """)

    # Seating history: tracks which hall each student was last placed in
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS seating_history (
            roll TEXT PRIMARY KEY,
            last_hall TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()