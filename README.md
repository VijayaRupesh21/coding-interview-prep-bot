# Coding Interview Prep Bot

A smart Discord bot that helps students practice Data Structures & Algorithms with daily questions, hints, solutions, and personalized analytics. Built with Python, discord.py and SQLite.

## Features
- Random DSA questions (difficulty & topic filters)
- Hints and solutions
- Persistent user stats (SQLite): attempted, solved, per-topic analytics
- `first_seen_at` and `last_active_at` tracking
- Weekly CSV + PDF reports (pandas + reportlab)
- DB migration & question loader scripts
- Easy deployment on Railway / Replit / VPS

## Quick Start

1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/coding-interview-prep-bot.git
cd coding-interview-prep-bot
```

2. Create venv & install deps
```bash
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate # Linux / macOS
pip install -r requirements.txt
```

3. Create `.env` (in project root)
```
DISCORD_TOKEN=PASTE_YOUR_TOKEN_HERE
```

4. Run migrations & load questions (one-time)
```bash
venv\Scripts\activate
python migrate_db.py
python load_questions_to_db.py
```

5. Run the bot
```bash
python bot_sqlite.py
```

## Commands
- `!question [difficulty|topic]` - get a question
- `!hint` - show hint for current question
- `!solution` - show solution and mark solved
- `!stats [@user]` - show stats

## Generate Weekly Reports (CSV + PDF)
```bash
python export_reports.py
```
Reports appear in `/reports/`.

## Deployment
Recommended: Railway. Add `DISCORD_TOKEN` environment variable and deploy.

## Contributing
PRs welcome. Don’t commit `.env` or `coding_prep_bot.db`.

## License
MIT
