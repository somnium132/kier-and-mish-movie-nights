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

REACTIONS_MSG = """🎬 **Screening in Progress: UP** 🎈🏠
━━━━━━━━━━━━━━━━━━━━━
Drop all your live thoughts, favorite quotes, crying moments 😭, and jokes right here so you don't talk over the audio!
*(Enjoy the movie!)* ✨"""

@client.event
async def on_ready():
    guild = client.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found.")
        await client.close()
        return

    # Check for screening room category
    screening_cat = discord.utils.get(guild.categories, name="📽️ SCREENING ROOM")
    
    # Check if live-reactions channel exists, if not create it
    live_channel = discord.utils.get(guild.text_channels, name="live-reactions")
    if not live_channel:
        live_channel = await guild.create_text_channel(
            name="live-reactions",
            category=screening_cat,
            topic="Real-time commentary, jokes, timestamps, and spoiler thoughts during the stream."
        )
        print("Created #live-reactions channel!")

    await live_channel.send(REACTIONS_MSG)
    print(f"Posted to #{live_channel.name}")
    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
