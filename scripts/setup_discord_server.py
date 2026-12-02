import os
import sys
import asyncio
import discord
from dotenv import load_dotenv

# Ensure UTF-8 output on Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

load_dotenv()

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = os.getenv("DISCORD_GUILD_ID")

intents = discord.Intents.default()
intents.guilds = True

client = discord.Client(intents=intents)

# Server structure definition
STRUCTURE = [
    {
        "category": "🎟️ THE LOBBY",
        "channels": [
            {"name": "schedule", "type": "text", "topic": "Movie nights, dates, times, and upcoming screening schedules."},
            {"name": "concessions", "type": "text", "topic": "General chatter, snack talk, hype, and memes."}
        ]
    },
    {
        "category": "🍿 THE WATCHLIST",
        "channels": [
            {"name": "to-watch", "type": "text", "topic": "Drop trailers, Letterboxd / IMDb links, and movie recommendations."},
            {"name": "roulette-wheel", "type": "text", "topic": "Random picks, coin flips, and polls when deciding what to watch."}
        ]
    },
    {
        "category": "📽️ SCREENING ROOM",
        "channels": [
            {"name": "Screen 1", "type": "voice"},
            {"name": "live-reactions", "type": "text", "topic": "Real-time commentary, jokes, timestamps, and spoiler thoughts during the stream."}
        ]
    },
    {
        "category": "⭐ THE ARCHIVE",
        "channels": [
            {"name": "reviews-and-ratings", "type": "text", "topic": "Star ratings, Letterboxd logs, and post-watch deep dives."},
            {"name": "tier-lists", "type": "text", "topic": "Ranking lists, awards, and hall of fame favorites."}
        ]
    }
]

WELCOME_MESSAGES = {
    "schedule": "🎬 **Welcome to The Screening Room!**\nUse this channel to organize dates, times, and pick upcoming watch nights.",
    "concessions": "🍿 **The Concession Stand is Open!**\nGrab your popcorn, snacks, drinks, and share what you're having tonight.",
    "to-watch": "📋 **The Watchlist Queue**\nDrop trailers, posters, IMDb or Letterboxd links to movies you want us to watch!",
    "live-reactions": "💬 **Live Reactions & Commentary**\nType here during the stream to share thoughts, jokes, and reactions without talking over dialogue!",
    "reviews-and-ratings": "⭐ **Post-Credits Review Hub**\nRate each movie out of 5 or 10, share your review, and track our viewing history!"
}

@client.event
async def on_ready():
    print(f"Logged in as {client.user} (ID: {client.user.id})")
    
    guild = None
    if GUILD_ID:
        try:
            guild = client.get_guild(int(GUILD_ID))
        except ValueError:
            pass
            
    if not guild:
        if len(client.guilds) > 0:
            guild = client.guilds[0]
        else:
            print("Error: The bot is not in any Discord servers. Invite it to your blank server first!")
            await client.close()
            return

    print(f"Target Server: {guild.name} (ID: {guild.id})")
    print("Building categories and channels...")

    for section in STRUCTURE:
        cat_name = section["category"]
        existing_cat = discord.utils.get(guild.categories, name=cat_name)
        if not existing_cat:
            existing_cat = await guild.create_category(cat_name)
            print(f"Created category: {cat_name}")
        else:
            print(f"Category already exists: {cat_name}")

        for ch in section["channels"]:
            ch_name = ch["name"]
            ch_type = ch["type"]
            topic = ch.get("topic", "")

            if ch_type == "text":
                existing_ch = discord.utils.get(existing_cat.text_channels, name=ch_name)
                if not existing_ch:
                    new_ch = await guild.create_text_channel(name=ch_name, category=existing_cat, topic=topic)
                    print(f"  - Created text channel: #{ch_name}")
                    if ch_name in WELCOME_MESSAGES:
                        await new_ch.send(WELCOME_MESSAGES[ch_name])
                else:
                    print(f"  - Text channel #{ch_name} already exists.")
            elif ch_type == "voice":
                existing_ch = discord.utils.get(existing_cat.voice_channels, name=ch_name)
                if not existing_ch:
                    await guild.create_voice_channel(name=ch_name, category=existing_cat)
                    print(f"  - Created voice channel: 🔊 {ch_name}")
                else:
                    print(f"  - Voice channel 🔊 {ch_name} already exists.")

    print("\n✅ Server setup is complete!")
    await client.close()

if __name__ == "__main__":
    if not TOKEN:
        print("Missing DISCORD_BOT_TOKEN in .env file.")
    else:
        client.run(TOKEN)
