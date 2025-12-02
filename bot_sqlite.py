#!/usr/bin/env python3
import os
import json
import random
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv

import discord
from discord.ext import commands

# === config ===
BASE = Path(__file__).parent
DB_PATH = BASE / 'coding_prep_bot.db'
QPATH = BASE / 'questions.json'

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
if not TOKEN:
    raise SystemExit('DISCORD_TOKEN not found in .env')

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# Load questions
with open(QPATH, 'r', encoding='utf-8-sig') as f:
    QUESTIONS = json.load(f)

# DB helpers
def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def init_db():
    # minimal ensure, migrations should be run separately
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, first_seen_at TEXT, last_active_at TEXT)''')
    cur.execute('''CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, question_id INTEGER, topic TEXT, status TEXT, timestamp TEXT)''')
    cur.execute('''CREATE TABLE IF NOT EXISTS user_topic_stats (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, topic TEXT, attempted INTEGER DEFAULT 0, solved INTEGER DEFAULT 0, UNIQUE(user_id, topic))''')
    cur.execute('''CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY, title TEXT, difficulty TEXT, topic TEXT, link TEXT, hint TEXT, solution TEXT)''')
    conn.commit()
    conn.close()

def ensure_user(user_id: int, username: str):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT user_id FROM users WHERE user_id = ?', (user_id,))
    row = cur.fetchone()
    if row is None:
        cur.execute('INSERT INTO users (user_id, username, first_seen_at, last_active_at) VALUES (?, ?, ?, ?)', (user_id, username, now_iso(), now_iso()))
    else:
        cur.execute('UPDATE users SET username = ?, last_active_at = ? WHERE user_id = ?', (username, now_iso(), user_id))
    conn.commit()
    conn.close()

def record_attempt(user_id: int, question_id: int, status: str, topic: str = None):
    conn = get_db_connection()
    cur = conn.cursor()
    ts = now_iso()
    cur.execute('INSERT INTO attempts (user_id, question_id, topic, status, timestamp) VALUES (?, ?, ?, ?, ?)', (user_id, question_id, topic, status, ts))
    if topic:
        cur.execute('INSERT OR IGNORE INTO user_topic_stats (user_id, topic, attempted, solved) VALUES (?, ?, 0, 0)', (user_id, topic))
        if status == 'attempted':
            cur.execute('UPDATE user_topic_stats SET attempted = attempted + 1 WHERE user_id = ? AND topic = ?', (user_id, topic))
        elif status == 'solved':
            cur.execute('UPDATE user_topic_stats SET solved = solved + 1 WHERE user_id = ? AND topic = ?', (user_id, topic))
    cur.execute('UPDATE users SET last_active_at = ? WHERE user_id = ?', (ts, user_id))
    conn.commit()
    conn.close()

def get_user_stats(user_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT COUNT(*) FROM attempts WHERE user_id = ?', (user_id,))
    attempted = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM attempts WHERE user_id = ? AND status = 'solved'", (user_id,))
    solved = cur.fetchone()[0] or 0
    cur.execute('SELECT topic, attempted, solved FROM user_topic_stats WHERE user_id = ?', (user_id,))
    rows = cur.fetchall()
    topic_stats = {r['topic']: {'attempted': r['attempted'], 'solved': r['solved']} for r in rows}
    conn.close()
    return attempted, solved, topic_stats

# question helpers
def get_questions_by_difficulty(diff: str):
    return [q for q in QUESTIONS if q.get('difficulty','').lower() == diff.lower()]

def get_questions_by_topic(topic: str):
    return [q for q in QUESTIONS if q.get('topic','').lower().startswith(topic.lower())]

# in-memory current question map
user_current_question = {}

# debug on_message (remove for production)
@bot.event
async def on_message(message):
    if message.author.bot:
        return
    print(f"[MSG] {message.author} in #{message.channel}: {message.content!r}")
    await bot.process_commands(message)

@bot.event
async def on_ready():
    init_db()
    print(f"✅ Logged in as {bot.user} (ID: {bot.user.id})")
    print('Bot is ready with SQLite stats tracking!')

@bot.command(name='question')
async def question(ctx, param: str = None):
    try:
        print(f"[CMD] question invoked by {ctx.author} (id={ctx.author.id}) with arg: {param!r}")
        ensure_user(ctx.author.id, ctx.author.name)
        q = None
        if param:
            diffs = ['easy', 'medium', 'hard']
            if param.lower() in diffs:
                pool = get_questions_by_difficulty(param)
                if pool: q = random.choice(pool)
            else:
                pool = get_questions_by_topic(param)
                if pool: q = random.choice(pool)
            if q is None:
                await ctx.send(f"⚠ No questions found for `{param}`. Try `!question easy` or `!question arrays`.")
                return
        else:
            q = random.choice(QUESTIONS)
        user_current_question[ctx.author.id] = q['id']
        description = f"**Topic:** {q['topic']}\n**Difficulty:** {q['difficulty']}\n**Link:** {q['link']}\n\nUse `!hint` for a hint or `!solution` to see the solution."
        embed = discord.Embed(title=f"🧠 Coding Question: {q['title']}", description=description, timestamp=datetime.now(timezone.utc))
        embed.set_footer(text=f"Question ID: {q['id']}")
        print(f"[CMD] sending embed for question id={q['id']} title={q['title']!r}")
        await ctx.send(embed=embed)
        record_attempt(ctx.author.id, q['id'], 'attempted', topic=q.get('topic'))
        print('[CMD] recorded attempt in DB')
    except Exception:
        import traceback; traceback.print_exc()
        try: await ctx.send('⚠ An error occurred while processing your command.')
        except: pass

@bot.command(name='hint')
async def hint(ctx):
    user_id = ctx.author.id
    if user_id not in user_current_question:
        await ctx.send("You don't have an active question. Use `!question` first.")
        return
    q = next((x for x in QUESTIONS if x['id'] == user_current_question[user_id]), None)
    if not q:
        await ctx.send("Couldn't find your question. Try `!question` again.")
        return
    await ctx.send(f"💡 **Hint for {q['title']}:** {q['hint']}") 

@bot.command(name='solution')
async def solution(ctx):
    user_id = ctx.author.id
    if user_id not in user_current_question:
        await ctx.send("You don't have an active question. Use `!question` first.")
        return
    q = next((x for x in QUESTIONS if x['id'] == user_current_question[user_id]), None)
    if not q:
        await ctx.send("Couldn't find your question. Try `!question` again.")
        return
    await ctx.send(f"✅ **Solution idea for {q['title']}:**\n{q['solution']}\n\nFor full implementation, check: {q['link']}")
    ensure_user(ctx.author.id, ctx.author.name)
    record_attempt(ctx.author.id, q['id'], 'solved', topic=q.get('topic'))

@bot.command(name='stats')
async def stats(ctx, member: discord.Member = None):
    if member is None:
        member = ctx.author
    attempted, solved, topic_stats = get_user_stats(member.id)
    if attempted == 0:
        await ctx.send(f"{member.display_name} has not attempted any questions yet.")
        return
    accuracy = (solved / attempted * 100) if attempted > 0 else 0.0
    lines = [f"**Questions Attempted:** {attempted}", f"**Questions Solved:** {solved}", f"**Accuracy:** {accuracy:.1f}%"]
    if topic_stats:
        lines.append("\n**Per-topic:**")
        for t, s in topic_stats.items():
            lines.append(f"- {t}: attempted {s['attempted']}, solved {s['solved']}")
    embed = discord.Embed(title=f"📊 Coding Stats for {member.display_name}", description="\n".join(lines), timestamp=datetime.now(timezone.utc))
    await ctx.send(embed=embed)

if __name__ == '__main__':
    bot.run(TOKEN)
