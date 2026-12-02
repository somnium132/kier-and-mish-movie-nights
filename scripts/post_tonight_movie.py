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
KIER_ID = 711808326391955548

intents = discord.Intents.default()
intents.guilds = True

client = discord.Client(intents=intents)

SCHEDULE_MSG = f"""🎬 **TONIGHT'S MOVIE NIGHT FEATURE** 🍿
━━━━━━━━━━━━━━━━━━━━━
🎞️ **Movie:** **Once We Were Us** (K-Movie) 🇰🇷✨
📍 **Screen:** 🔊 **Screen 1**
👥 **Audience:** <@{KIER_ID}> & <@{MISHII_ID}>

━━━━━━━━━━━━━━━━━━━━━
Grab your snacks from #concessions and get ready! Enjoy watching! 🍿✨"""

@client.event
async def on_ready():
    guild = client.get_guild(GUILD_ID)
    if not guild:
        print("Guild not found.")
        await client.close()
        return

    # Post confirmation in #to-watch
    to_watch_channel = discord.utils.get(guild.text_channels, name="to-watch")
    if to_watch_channel:
        embed = discord.Embed(
            title="✅ Added to Watchlist!",
            description="🎬 **Once We Were Us** (K-Movie) 🇰🇷\n*Queued up for tonight's movie night!*",
            color=0x9B59B6
        )
        embed.set_footer(text="Total queued: 6 movies | Selected for tonight!")
        sent_tw = await to_watch_channel.send(embed=embed)
        await sent_tw.add_reaction("🍿")
        await sent_tw.add_reaction("🇰🇷")
        print("Posted embed in #to-watch")

    # Post schedule announcement in #schedule
    schedule_channel = discord.utils.get(guild.text_channels, name="schedule")
    if schedule_channel:
        sent_sc = await schedule_channel.send(SCHEDULE_MSG)
        await sent_sc.add_reaction("🍿")
        await sent_sc.add_reaction("✨")
        await sent_sc.add_reaction("🎬")
        print("Posted announcement in #schedule")

    await client.close()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
