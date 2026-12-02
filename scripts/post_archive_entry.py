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

MESSAGE = """🏆 **THE ARCHIVE — OFFICIAL ENTRY #01** 🎈🏠
━━━━━━━━━━━━━━━━━━━━━
**Movie:** **UP (2009)**
⭐ **Kier's Rating:** `10/10` *(Masterpiece)*
💬 **Highlight:** *Nagkabalikan yung mga anak ni Kevin!* 🐣
💭 **Verdict:** *Nostalgic, childhood comfort film.*

━━━━━━━━━━━━━━━━━━━━━
Waiting for **mishii's** official review to complete the double score card! 📝✨
Then up next: 🎬 **How to Lose a Guy in 10 Days!** 💛💎"""

@client.event
async def on_ready():
    guild = client.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found.")
        await client.close()
        return

    archive_channel = discord.utils.get(guild.text_channels, name="reviews-and-ratings")
    if archive_channel:
        sent = await archive_channel.send(MESSAGE)
        await sent.add_reaction("🎈")
        await sent.add_reaction("⭐")
        await sent.add_reaction("🍿")
        print(f"Posted archive entry to #{archive_channel.name}")
    else:
        print("Channel not found.")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
