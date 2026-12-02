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

MESSAGE = "baliw kita pala yung info ng website anyways, if poidi pu i-vid daw pu ng reaction niu (optional) 😭📹✨"

intents = discord.Intents.default()
client = discord.Client(intents=intents)

@client.event
async def on_ready():
    guild = client.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found.")
        await client.close()
        return

    channel = discord.utils.get(guild.text_channels, name="concessions")
    if not channel:
        channel = discord.utils.get(guild.text_channels, name="general")

    if channel:
        sent = await channel.send(content=MESSAGE)
        await sent.add_reaction("😭")
        await sent.add_reaction("📹")
        print(f"Message sent to #{channel.name}")
    else:
        print("Channel not found.")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
