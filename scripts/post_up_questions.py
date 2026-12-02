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

POLL_QUESTION = """🎈 **POST-MOVIE DISCUSSION: UP** 🏠
━━━━━━━━━━━━━━━━━━━━━
**How was the UP movie for you two?** 🥺🍿

1️⃣ Did you cry during the opening 10 minutes? 😭 (Be honest!)
2️⃣ What was your favorite moment or character? (Russell, Dug, Kevin, or Carl?)
3️⃣ What's your final rating out of 10? ⭐

*(Drop your thoughts below before movie #2 starts!)* ✨"""

@client.event
async def on_ready():
    guild = client.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found.")
        await client.close()
        return

    # Post to reviews-and-ratings
    target_channel = discord.utils.get(guild.text_channels, name="reviews-and-ratings")
    if not target_channel:
        target_channel = discord.utils.get(guild.text_channels, name="live-reactions")

    if target_channel:
        msg = await target_channel.send(POLL_QUESTION)
        # Add quick reaction emojis
        await msg.add_reaction("😭")
        await msg.add_reaction("❤️")
        await msg.add_reaction("⭐")
        print(f"Posted discussion questions to #{target_channel.name}")
    else:
        print("Channel not found.")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
