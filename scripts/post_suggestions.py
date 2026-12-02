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

MESSAGES = {
    "live-reactions": """🎬 **Screening in Progress: UP** 🎈
Drop all your live thoughts, favorite quotes, crying moments 😭, and jokes right here so you don't talk over the audio!
*(No spoilers for first-time viewers!)* ✨""",

    "concessions": """🍿 **Snack Check!** 🍫🥤
What is everyone munching on tonight? Drop your popcorn, drinks, or midnight snacks here! 🍕""",

    "to-watch": """💡 **Upcoming Movie Night Double Feature Ideas:**
1. 📼 **2000s Rom-Coms:** *10 Things I Hate About You* & *Crazy, Stupid, Love*
2. 🍃 **Cozy Studio Ghibli:** *Spirited Away* & *Howl's Moving Castle*
3. 🔍 **Whodunit Mystery:** *Knives Out* & *Glass Onion*
4. 🚀 **Animation Gems:** *WALL-E* & *Spider-Man: Into the Spider-Verse*

React with 🍿 to vote on what to watch next!""",

    "reviews-and-ratings": """⭐ **Movie Log Template for Tonight**
Once the credits roll, copy and paste this to log your review:

> 🎬 **Movie:** 
> ⭐ **Rating:** /10
> 💬 **Favorite Scene:**
> 💭 **Quick Review:**"""
}

@client.event
async def on_ready():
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

    print(f"Logged in as {client.user}, posting suggestions...")

    for ch_name, text in MESSAGES.items():
        channel = discord.utils.get(guild.text_channels, name=ch_name)
        if channel:
            await channel.send(text)
            print(f"Posted to #{channel.name}")
        else:
            print(f"Channel #{ch_name} not found.")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
