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
GUILD_ID = int(os.getenv("DISCORD_GUILD_ID"))

intents = discord.Intents.default()
intents.guilds = True

client = discord.Client(intents=intents)

COMPLETION_MSG = """🎬 **DOUBLE FEATURE CONCLUDED!** 🏆✨
━━━━━━━━━━━━━━━━━━━━━
🎉 **Congratulations Kier & mish!** You officially survived and finished tonight's double bill:

1️⃣ **UP** 🎈🏠 *(Tears, nostalgia & Kevin's babies)*
2️⃣ **How to Lose a Guy in 10 Days** 💎💛 *(Chaos, love fern & classic 2000s rom-com vibes)*

━━━━━━━━━━━━━━━━━━━━━
Don't forget to drop your ratings & thoughts for Movie #2 in #reviews-and-ratings when you wake up! 

Rest well and sweet dreams both of you! 🌙🍿💤
"""

@client.event
async def on_ready():
    guild = client.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found.")
        await client.close()
        return

    # Post to schedule and reviews-and-ratings
    for ch_name in ["schedule", "reviews-and-ratings"]:
        ch = discord.utils.get(guild.text_channels, name=ch_name)
        if ch:
            sent = await ch.send(COMPLETION_MSG)
            await sent.add_reaction("🎉")
            await sent.add_reaction("❤️")
            await sent.add_reaction("💤")
            print(f"Posted to #{ch.name}")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
