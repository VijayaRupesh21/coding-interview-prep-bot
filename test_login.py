import os, sys
from dotenv import load_dotenv
load_dotenv()
token = os.getenv("DISCORD_TOKEN")
print("1) Current working dir:", os.getcwd())
print("2) DISCORD_TOKEN repr:", repr(token))
print("3) Token length:", len(token) if token else 0)
try:
    import discord
    print("4) discord.py imported, version:", discord.__version__)
except Exception as e:
    print("4) ERROR importing discord:", type(e).__name__, e)
    sys.exit(1)
client = discord.Client(intents=discord.Intents.default())
try:
    print("5) Attempting client.login(...) - this will raise if token invalid")
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(client.login(token))
    print("6) client.login() succeeded — now closing client")
    loop.run_until_complete(client.close())
    loop.close()
except Exception as e:
    print("ERROR during login:", type(e).__name__, e)
    try:
        loop.close()
    except Exception:
        pass
    sys.exit(1)
print("All checks passed.")
