#!/usr/bin/env python3
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

BASE = Path(__file__).parent
DB_PATH = BASE / 'coding_prep_bot.db'
OUT_DIR = BASE / 'reports'
OUT_DIR.mkdir(exist_ok=True)

def get_week_range(days_back=7):
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days_back)
    return start.isoformat(), end.isoformat()

def fetch_user_list(conn):
    cur = conn.cursor()
    cur.execute('SELECT user_id, username FROM users')
    return cur.fetchall()

def fetch_attempts_for_user(conn, user_id, start_iso, end_iso):
    cur = conn.cursor()
    cur.execute("""
        SELECT a.timestamp, a.question_id, a.topic, a.status, q.title
        FROM attempts a
        LEFT JOIN questions q ON q.id = a.question_id
        WHERE a.user_id = ? AND a.timestamp BETWEEN ? AND ?
        ORDER BY a.timestamp ASC
    """, (user_id, start_iso, end_iso))
    return cur.fetchall()

def generate_csv_for_user(user_row, rows, start, end):
    user_id, username = user_row
    df = pd.DataFrame(rows, columns=['timestamp', 'question_id', 'topic', 'status', 'title'])
    if df.empty:
        print(f'No attempts for {username} in the period.')
        return None
    fname = OUT_DIR / f'report_{username}_{user_id}_{start[:10]}_to_{end[:10]}.csv'
    df.to_csv(fname, index=False)
    print('Saved CSV:', fname)
    return fname

def generate_pdf_for_user(user_row, csv_path, start, end):
    user_id, username = user_row
    pdf_path = csv_path.with_suffix('.pdf')
    c = canvas.Canvas(str(pdf_path), pagesize=letter)
    w, h = letter
    c.setFont('Helvetica-Bold', 14)
    c.drawString(40, h - 40, f'Weekly Report for {username} (id: {user_id})')
    c.setFont('Helvetica', 10)
    c.drawString(40, h - 60, f'Period: {start} to {end}')
    df = pd.read_csv(csv_path)
    y = h - 90
    c.setFont('Helvetica-Bold', 9)
    headers = ['timestamp', 'question_id', 'topic', 'status', 'title']
    x_positions = [40, 160, 240, 320, 380]
    for i, hname in enumerate(headers):
        c.drawString(x_positions[i], y, hname)
    y -= 12
    c.setFont('Helvetica', 9)
    for _, row in df.iterrows():
        if y < 40:
            c.showPage()
            y = h - 40
        c.drawString(x_positions[0], y, str(row['timestamp'])[:19])
        c.drawString(x_positions[1], y, str(row['question_id']))
        c.drawString(x_positions[2], y, str(row['topic']))
        c.drawString(x_positions[3], y, str(row['status']))
        c.drawString(x_positions[4], y, str(row['title'])[:60])
        y -= 12
    c.save()
    print('Saved PDF:', pdf_path)
    return pdf_path

def main(week_days=7):
    start_iso, end_iso = get_week_range(week_days)
    conn = sqlite3.connect(DB_PATH)
    users = fetch_user_list(conn)
    for u in users:
        user_id, username = u
        rows = fetch_attempts_for_user(conn, user_id, start_iso, end_iso)
        if not rows:
            continue
        csv_path = generate_csv_for_user(u, rows, start_iso, end_iso)
        if csv_path:
            generate_pdf_for_user(u, csv_path, start_iso, end_iso)
    conn.close()
    print('Done. Reports in:', OUT_DIR)

if __name__ == '__main__':
    main(7)
