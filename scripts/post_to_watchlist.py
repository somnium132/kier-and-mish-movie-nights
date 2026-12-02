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
MISHII_ID = 874479651454595182

intents = discord.Intents.default()
intents.guilds = True

client = discord.Client(intents=intents)

MESSAGE = f"""🍿 **NEW RECOMMENDATIONS ADDED TO THE WATCHLIST!** 🎬✨
━━━━━━━━━━━━━━━━━━━━━
Thank you so much <@{MISHII_ID}> for the awesome recommendations! 💛

📋 **Newly Queued Movies & Stories:**
• 📼 **VOICEMAILS FOR ISABELLE**
• 📝 **THE LIFE LIST**
• 💜 **PURPLE HEARTS**
• ✈️ **PEOPLE WE MEET ON VACATION**

━━━━━━━━━━━━━━━━━━━━━
Ready for the next movie night pick! 🎟️✨"""

@client.event
async def on_ready():
    guild = client.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found.")
        await client.close()
        return

    to_watch_channel = discord.utils.get(guild.text_channels, name="to-watch")
    if to_watch_channel:
        sent = await to_watch_channel.send(MESSAGE)
        await sent.add_reaction("🍿")
        await sent.add_reaction("❤️")
        await sent.add_reaction("✨")
        print(f"Posted to #{to_watch_channel.name}")
    else:
        print("Channel #to-watch not found.")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
