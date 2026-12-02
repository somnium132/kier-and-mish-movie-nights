import os
import sys
import asyncio
import discord
from dotenv import load_dotenv

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

load_dotenv()

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = os.getenv("DISCORD_GUILD_ID")

intents = discord.Intents.default()
intents.guilds = True

client = discord.Client(intents=intents)

ANNOUNCEMENT = """📢 **TONIGHT'S DOUBLE FEATURE** 🍿
━━━━━━━━━━━━━━━━━━━━━
🕒 **Time:** `9:20 PM onwards`
📍 **Screen:** 🔊 **Screen 1**

🎞️ **Movie Lineup:**
1️⃣ **UP** (🎈🏠)
2️⃣ **How to Lose a Guy in 10 Days!** (💎💛)

━━━━━━━━━━━━━━━━━━━━━
Grab your snacks from #concessions, and drop your live comments in #live-reactions! See you there! ✨
"""

@client.event
async def on_ready():
    print(f"Logged in as {client.user}")
    
    guild = None
    if GUILD_ID:
        try:
            guild = client.get_guild(int(GUILD_ID))
        except ValueError:
            pass

    if not guild and len(client.guilds) > 0:
        guild = client.guilds[0]

    if not guild:
        print("Guild not found.")
        await client.close()
        return

    # Find schedule channel
    schedule_channel = discord.utils.get(guild.text_channels, name="schedule")
    if schedule_channel:
        sent_msg = await schedule_channel.send(ANNOUNCEMENT)
        print(f"Announcement posted to #{schedule_channel.name} (Message ID: {sent_msg.id})")
    else:
        print("Could not find #schedule channel.")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
