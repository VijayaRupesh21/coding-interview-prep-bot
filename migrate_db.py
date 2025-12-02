import sqlite3
from pathlib import Path

BASE = Path(__file__).parent
DB_PATH = BASE / "coding_prep_bot.db"

def column_exists(conn, table, column):
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table});")
    cols = [row[1] for row in cur.fetchall()]
    return column in cols

def migrate():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # users table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_seen_at TEXT,
            last_active_at TEXT
        );
    ''')

    # attempts base structure (without topic initially)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            question_id INTEGER,
            status TEXT,
            timestamp TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
    ''')

    # add topic column if missing
    if not column_exists(conn, 'attempts', 'topic'):
        print('Adding topic column to attempts table...')
        cur.execute('ALTER TABLE attempts ADD COLUMN topic TEXT;')

    # user_topic_stats
    cur.execute('''
        CREATE TABLE IF NOT EXISTS user_topic_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            topic TEXT,
            attempted INTEGER DEFAULT 0,
            solved INTEGER DEFAULT 0,
            UNIQUE(user_id, topic),
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
    ''')

    # questions table (store question bank)
    cur.execute('''
        CREATE TABLE IF NOT EXISTS questions (
           id INTEGER PRIMARY KEY,
           title TEXT,
           difficulty TEXT,
           topic TEXT,
           link TEXT,
           hint TEXT,
           solution TEXT
        );
    ''')

    # indexes
    cur.execute('CREATE INDEX IF NOT EXISTS idx_attempts_user ON attempts(user_id);')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_attempts_topic ON attempts(topic);')
    cur.execute('CREATE INDEX IF NOT EXISTS idx_user_topic ON user_topic_stats(user_id, topic);')

    conn.commit()
    conn.close()
    print('Migration complete.')

if __name__ == '__main__':
    migrate()
