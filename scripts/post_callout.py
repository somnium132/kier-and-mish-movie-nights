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
KIER_ID = 711808326391955548
MISHII_ID = 874479651454595182

intents = discord.Intents.default()
intents.guilds = True

client = discord.Client(intents=intents)

MESSAGE = f"Hoy <@{KIER_ID}> uwi ka na raw! Manonood pa raw kayo ni <@{MISHII_ID}>! 🍿🎬💨"

@client.event
async def on_ready():
    guild = client.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found.")
        await client.close()
        return

    # Post to concessions or schedule channel
    target_channel = discord.utils.get(guild.text_channels, name="concessions")
    if not target_channel:
        target_channel = discord.utils.get(guild.text_channels, name="schedule")

    if target_channel:
        sent = await target_channel.send(MESSAGE)
        await sent.add_reaction("🏠")
        await sent.add_reaction("🍿")
        print(f"Posted to #{target_channel.name}")
    else:
        print("Channel not found.")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
