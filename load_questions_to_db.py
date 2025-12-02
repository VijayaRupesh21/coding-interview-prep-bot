import sqlite3, json
from pathlib import Path

BASE = Path(__file__).parent
DB_PATH = BASE / 'coding_prep_bot.db'
QPATH = BASE / 'questions.json'

def load_questions():
    with open(QPATH, 'r', encoding='utf-8') as f:
        questions = json.load(f)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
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
    for q in questions:
        cur.execute('''
            INSERT OR REPLACE INTO questions (id, title, difficulty, topic, link, hint, solution)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (q.get('id'), q.get('title'), q.get('difficulty'), q.get('topic'), q.get('link'), q.get('hint'), q.get('solution')))
    conn.commit()
    conn.close()
    print('Loaded questions into DB.')

if __name__ == '__main__':
    load_questions()
