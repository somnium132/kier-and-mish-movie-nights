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

PHOTO_PATH = r"C:\Users\kierb\.gemini\antigravity\brain\4d5d5587-7cb3-455a-b395-4e7ed05dbf62\.user_uploaded\media_1795953662632_0b21ead6.jpg"

MESSAGE = f"""kier misses youu so much, yk <@{MISHII_ID}>. he thinks about you all day, even in the smallest and most random moments. sometimes he sees or hears something and immediately thinks of you, wishing he could tell you about it right away. he misses talking to you, hearing about your day, laughing with you over the silliest things, and just having you around .

and oh he wants me to send you this: https://i-mishu.vercel.app  make sure daw pu to turn your volume up and much better daw sa lappy! enjoyyyyy 🥺💛✨"""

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
        file = discord.File(PHOTO_PATH, filename="nailong_sad.jpg")
        sent = await channel.send(content=MESSAGE, file=file)
        await sent.add_reaction("🥺")
        await sent.add_reaction("💛")
        await sent.add_reaction("✨")
        print(f"Message sent to #{channel.name}")
    else:
        print("Channel not found.")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
