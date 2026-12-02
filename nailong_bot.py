import os
import sys
import json
import time
import uuid
import random
import asyncio
import datetime
import urllib.parse
import aiohttp
import discord
from discord import app_commands
from aiohttp import web
from dotenv import load_dotenv

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

load_dotenv()

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = int(os.getenv("DISCORD_GUILD_ID"))
WEB_PORT = int(os.getenv("WEB_PORT", "8080"))
WEB_PASSCODE = os.getenv("WEB_PASSCODE", "").strip()

BASE_DIR = os.path.dirname(__file__)
DATA_FILE = os.path.join(BASE_DIR, "watchlist.json")
META_FILE = os.path.join(BASE_DIR, "watchlist_meta.json")
WATCHED_FILE = os.path.join(BASE_DIR, "watched.json")
SCHEDULE_FILE = os.path.join(BASE_DIR, "schedule.json")
WEB_INDEX = os.path.join(BASE_DIR, "public", "index.html")

MENTION_MAP = {
    "@mishii": "<@874479651454595182>",
    "@Kier": "<@711808326391955548>",
    "@kier": "<@711808326391955548>",
}

MOVIE_CACHE = {}
INTERMISSION_TASK = None
INTERMISSION_ENDS_AT = 0

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def load_watchlist():
    return load_json(DATA_FILE, [])

def save_watchlist(items):
    save_json(DATA_FILE, items)

def load_meta():
    return load_json(META_FILE, {})

def save_meta(meta):
    save_json(META_FILE, meta)

def load_watched():
    return load_json(WATCHED_FILE, [])

def save_watched(items):
    save_json(WATCHED_FILE, items)

def load_schedule():
    return load_json(SCHEDULE_FILE, [])

def save_schedule(items):
    save_json(SCHEDULE_FILE, items)

def format_mentions(text):
    for key, val in MENTION_MAP.items():
        text = text.replace(key, val)
    return text

intents = discord.Intents.default()
intents.guilds = True

client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

@tree.command(name="pick", description="Spin the roulette wheel to pick tonight's movie!")
async def pick_movie(interaction: discord.Interaction):
    watchlist = load_watchlist()
    if not watchlist:
        await interaction.response.send_message(
            "⚠️ The watchlist is empty! Add some movies first using `/add`.",
            ephemeral=True
        )
        return

    await interaction.response.send_message("🎰 **Spinning the movie roulette wheel...** 🍿")
    msg = await interaction.original_response()

    stages = [
        "🎲 *Shuffling titles...*",
        "📽️ *Loading film reel...*",
        "✨ *Picking tonight's winner...*"
    ]
    for stage in stages:
        await asyncio.sleep(1)
        await msg.edit(content=f"🎰 **Spinning the movie roulette wheel...**\n{stage}")

    chosen = random.choice(watchlist)
    await asyncio.sleep(1)

    result_text = f"""🎉 **THE WHEEL HAS SPOKEN!** 🎬🍿
━━━━━━━━━━━━━━━━━━━━━
🏆 Tonight's Pick: **{chosen}**
━━━━━━━━━━━━━━━━━━━━━
Grab your popcorn and hop into 🔊 **Screen 1**! ✨"""
    await msg.edit(content=result_text)

@tree.command(name="list", description="View all movies currently on the watchlist.")
async def view_list(interaction: discord.Interaction):
    watchlist = load_watchlist()
    if not watchlist:
        await interaction.response.send_message("📋 Watchlist is currently empty! Use `/add` to add movies.", ephemeral=True)
        return

    meta = load_meta()
    lines = []
    for i, item in enumerate(watchlist):
        sug = meta.get(item.lower(), {}).get("suggested_by", "")
        tag = f" *(by {sug})*" if sug else ""
        lines.append(f"`{i+1}.` {item}{tag}")
    embed = discord.Embed(
        title="🍿 Current Movie Watchlist",
        description="\n".join(lines),
        color=0xF5C518
    )
    embed.set_footer(text=f"Total: {len(watchlist)} movies | Use /pick to spin the wheel!")
    await interaction.response.send_message(embed=embed)

@tree.command(name="add", description="Add a movie to the watchlist.")
@app_commands.describe(title="Title of the movie to add")
async def add_movie(interaction: discord.Interaction, title: str):
    clean_title = title.strip()
    watchlist = load_watchlist()
    if clean_title in watchlist:
        await interaction.response.send_message(f"⚠️ **{clean_title}** is already in the watchlist!", ephemeral=True)
        return

    watchlist.append(clean_title)
    save_watchlist(watchlist)

    embed = discord.Embed(
        title="✅ Added to Watchlist!",
        description=f"🎬 **{clean_title}**\nAdded by {interaction.user.mention}",
        color=0x2ECC71
    )
    embed.set_footer(text=f"Total queued: {len(watchlist)} movies")
    await interaction.response.send_message(embed=embed)

# --- Auth Middleware ---
@web.middleware
async def auth_middleware(request, handler):
    if WEB_PASSCODE and request.path.startswith("/api/") and request.path not in ("/api/auth", "/api/status"):
        provided = request.headers.get("X-Passcode", "")
        if provided != WEB_PASSCODE:
            return web.json_response({"error": "Passcode required."}, status=401)
    return await handler(request)

async def handle_auth_check(request):
    return web.json_response({"required": bool(WEB_PASSCODE)})

async def handle_auth_verify(request):
    data = await request.json()
    code = data.get("passcode", "")
    if not WEB_PASSCODE or code == WEB_PASSCODE:
        return web.json_response({"ok": True})
    return web.json_response({"ok": False, "error": "Wrong passcode."}, status=401)

# --- Web App Handlers ---
async def handle_index(request):
    return web.FileResponse(WEB_INDEX)

async def handle_favicon(request):
    return web.FileResponse(os.path.join(BASE_DIR, "public", "favicon.svg"))

async def handle_status(request):
    guild = client.get_guild(GUILD_ID)
    channels = []
    if guild:
        channels = [{"id": str(ch.id), "name": ch.name} for ch in guild.text_channels]
    return web.json_response({
        "ready": client.is_ready(),
        "bot_name": str(client.user) if client.user else "Nailong",
        "channels": channels,
        "auth_required": bool(WEB_PASSCODE),
        "intermission_ends_at": INTERMISSION_ENDS_AT
    })

async def handle_send(request):
    data = await request.json()
    channel_id = int(data.get("channel_id", 0))
    content = format_mentions(data.get("content", "").strip())
    if not content:
        return web.json_response({"error": "Message cannot be empty."}, status=400)

    channel = client.get_channel(channel_id)
    if not channel:
        return web.json_response({"error": "Channel not found."}, status=404)

    await channel.send(content)
    return web.json_response({"ok": True, "channel": channel.name})

async def handle_messages(request):
    channel_id = int(request.query.get("channel_id", 0))
    channel = client.get_channel(channel_id)
    if not channel:
        return web.json_response({"messages": []})
    msgs = []
    try:
        async for m in channel.history(limit=8):
            msgs.append({
                "author": m.author.display_name,
                "content": m.content or ("[Embed]" if m.embeds else "[Attachment]"),
                "time": m.created_at.strftime("%H:%M")
            })
        msgs.reverse()
    except Exception:
        pass
    return web.json_response({"messages": msgs})

async def fetch_imdb_suggestions(q, limit=6):
    q = q.strip()
    if len(q) < 2:
        return []
    cache_key = q.lower()
    if cache_key in MOVIE_CACHE:
        return MOVIE_CACHE[cache_key][:limit]

    first_char = q[0].lower() if q[0].isalpha() else "x"
    encoded = urllib.parse.quote(cache_key)
    url = f"https://v3.sg.media-imdb.com/suggestion/{first_char}/{encoded}.json"

    results = []
    try:
        async with aiohttp.ClientSession(headers={"User-Agent": "Mozilla/5.0"}) as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    for item in data.get("d", []):
                        imdb_id = item.get("id", "")
                        if not imdb_id.startswith("tt"):
                            continue
                        poster = item.get("i", {}).get("imageUrl", "")
                        if poster and "._V1_." in poster:
                            poster = poster.replace("._V1_.", "._V1_UX320_.")
                        results.append({
                            "id": imdb_id,
                            "title": item.get("l", ""),
                            "year": item.get("y", ""),
                            "type": item.get("q", "movie"),
                            "cast": item.get("s", ""),
                            "poster": poster,
                            "imdb_url": f"https://www.imdb.com/title/{imdb_id}/"
                        })
                        if len(results) >= 6:
                            break
        MOVIE_CACHE[cache_key] = results
    except Exception as e:
        print(f"Movie search error: {e}")

    return results[:limit]

DESC_CACHE = {}

async def fetch_justwatch_details(title):
    q = title.strip()
    if len(q) < 2:
        return {}
    key = q.lower()
    if key in DESC_CACHE:
        return DESC_CACHE[key]

    gql = '''query($q: String!) {
      popularTitles(country: "US", filter: { searchQuery: $q }, first: 1) {
        edges {
          node {
            content(country: "US", language: "en") {
              shortDescription
              runtime
              genres { translation(language: "en") }
              scoring { imdbScore }
            }
          }
        }
      }
    }'''
    info = {}
    try:
        async with aiohttp.ClientSession(headers={"User-Agent": "Mozilla/5.0"}) as session:
            async with session.post(
                "https://apis.justwatch.com/graphql",
                json={"query": gql, "variables": {"q": q}},
                timeout=aiohttp.ClientTimeout(total=8)
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    edges = (data.get("data") or {}).get("popularTitles", {}).get("edges", [])
                    if edges:
                        c = edges[0]["node"]["content"] or {}
                        genres = [g.get("translation") for g in (c.get("genres") or []) if g.get("translation")]
                        info = {
                            "description": (c.get("shortDescription") or "").strip(),
                            "runtime": c.get("runtime") or 0,
                            "genres": genres,
                            "imdb_score": (c.get("scoring") or {}).get("imdbScore")
                        }
        DESC_CACHE[key] = info
    except Exception as e:
        print(f"JustWatch fetch error: {e}")
    return info

async def enrich_movie_entry(title, existing_entry=None):
    entry = dict(existing_entry or {})
    tasks = []
    need_imdb = not entry.get("poster")
    need_desc = not entry.get("description")
    if need_imdb:
        tasks.append(fetch_imdb_suggestions(title, limit=1))
    if need_desc:
        tasks.append(fetch_justwatch_details(title))
    if not tasks:
        return entry, False

    results = await asyncio.gather(*tasks)
    idx = 0
    changed = False
    if need_imdb:
        hits = results[idx]
        idx += 1
        if hits:
            sug = entry.get("suggested_by", "")
            entry.update(hits[0])
            if sug:
                entry["suggested_by"] = sug
            changed = True
    if need_desc:
        jw = results[idx]
        if jw:
            for k, v in jw.items():
                if v:
                    entry[k] = v
            changed = True
    return entry, changed

async def handle_get_watchlist(request):
    movies = load_watchlist()
    meta = load_meta()
    watched = load_watched()
    all_titles = list(dict.fromkeys(movies + [w.get("title", "") for w in watched if w.get("title")]))
    missing = [m for m in all_titles if not meta.get(m.lower(), {}).get("poster") or not meta.get(m.lower(), {}).get("description")]
    if missing:
        enriched = await asyncio.gather(*(enrich_movie_entry(m, meta.get(m.lower())) for m in missing))
        updated = False
        for m, (entry, changed) in zip(missing, enriched):
            if changed and entry:
                meta[m.lower()] = entry
                updated = True
        if updated:
            save_meta(meta)
    details = {m: meta.get(m.lower(), {}) for m in all_titles}
    return web.json_response({"movies": movies, "details": details, "watched": watched})

async def handle_add_watchlist(request):
    data = await request.json()
    title = data.get("title", "").strip()
    suggested_by = data.get("suggested_by", "").strip()
    sync_discord = data.get("sync_discord", True)

    if not title:
        return web.json_response({"error": "Title required."}, status=400)

    watchlist = load_watchlist()
    meta = load_meta()

    already_in = title in watchlist
    if not already_in:
        watchlist.append(title)
        save_watchlist(watchlist)

    entry, _ = await enrich_movie_entry(title, meta.get(title.lower()))
    if suggested_by:
        entry["suggested_by"] = suggested_by
    if entry:
        meta[title.lower()] = entry
        save_meta(meta)

    if sync_discord and not already_in:
        guild = client.get_guild(GUILD_ID)
        if guild:
            ch = discord.utils.get(guild.text_channels, name="to-watch")
            if ch:
                embed = discord.Embed(
                    title=f"🍿 Added to Watchlist: {title}",
                    color=0x1877F2
                )
                if entry.get("year"):
                    embed.add_field(name="Release", value=f"{entry['year']} • {entry.get('type', 'movie')}", inline=True)
                if suggested_by:
                    embed.add_field(name="Suggested by", value=f"**{suggested_by}**", inline=True)
                if entry.get("cast"):
                    embed.add_field(name="Starring", value=entry["cast"], inline=False)
                if entry.get("poster"):
                    embed.set_thumbnail(url=entry["poster"])
                sent = await ch.send(embed=embed)
                await sent.add_reaction("🍿")
                await sent.add_reaction("👀")

    return web.json_response({"ok": True, "movies": watchlist})

async def handle_delete_watchlist(request):
    data = await request.json()
    title = data.get("title", "").strip()
    watchlist = [m for m in load_watchlist() if m != title]
    save_watchlist(watchlist)
    return web.json_response({"ok": True, "movies": watchlist})

async def handle_mark_watched(request):
    data = await request.json()
    title = data.get("title", "").strip()
    if not title:
        return web.json_response({"error": "Title required."}, status=400)

    watchlist = [m for m in load_watchlist() if m != title]
    save_watchlist(watchlist)

    meta = load_meta()
    suggested_by = meta.get(title.lower(), {}).get("suggested_by", "")
    watched = [w for w in load_watched() if w.get("title", "").lower() != title.lower()]
    now = datetime.datetime.now()
    watched_at = data.get("watched_at", "").strip() or now.strftime("%Y-%m-%d %H:%M")
    weekday = data.get("weekday")
    if weekday is None:
        weekday = now.weekday()
    watched.append({
        "title": title,
        "watched_at": watched_at,
        "weekday": int(weekday),  # 0=Mon .. 6=Sun
        "suggested_by": suggested_by
    })
    save_watched(watched)
    return web.json_response({"ok": True, "movies": watchlist, "watched": watched})

async def handle_delete_watched(request):
    data = await request.json()
    title = data.get("title", "").strip()
    watched = [w for w in load_watched() if w.get("title") != title]
    save_watched(watched)
    return web.json_response({"ok": True, "watched": watched})

async def handle_spin(request):
    data = await request.json()
    channel_id = int(data.get("channel_id", 0))
    watchlist = load_watchlist()
    if not watchlist:
        return web.json_response({"error": "Watchlist is empty!"}, status=400)
    requested = data.get("picked", "").strip()
    chosen = requested if requested in watchlist else random.choice(watchlist)
    guild = client.get_guild(GUILD_ID)
    channel = discord.utils.get(guild.text_channels, name="roulette-wheel") if guild else None
    if not channel:
        channel = client.get_channel(channel_id)
    if channel:
        meta_entry = load_meta().get(chosen.lower(), {})
        if meta_entry.get("poster") or meta_entry.get("description"):
            embed = discord.Embed(
                title=f"🎉 THE WHEEL HAS SPOKEN: {chosen}",
                description=meta_entry.get("description") or "Grab your popcorn and hop into 🔊 **Screen 1**! ✨",
                color=0xF5C518
            )
            if meta_entry.get("year"):
                embed.add_field(name="Release", value=f"{meta_entry['year']}", inline=True)
            if meta_entry.get("imdb_score"):
                embed.add_field(name="IMDb", value=f"⭐ {meta_entry['imdb_score']}", inline=True)
            if meta_entry.get("poster"):
                embed.set_thumbnail(url=meta_entry["poster"])
            await channel.send(content="🎰 **Tonight's Roulette Winner!** Hop into 🔊 **Screen 1**! 🍿✨", embed=embed)
        else:
            await channel.send(f"🎉 **THE WHEEL HAS SPOKEN!** 🎬🍿\nTonight's Pick: **{chosen}**\nGrab your popcorn and hop into 🔊 **Screen 1**! ✨")
    return web.json_response({"ok": True, "picked": chosen})

async def intermission_timer_coro(minutes, schedule_ch):
    global INTERMISSION_ENDS_AT
    try:
        await asyncio.sleep(minutes * 60)
        INTERMISSION_ENDS_AT = 0
        await schedule_ch.send(
            "⏰ **INTERMISSION IS OVER!** <@711808326391955548> <@874479651454595182>\n"
            "Time to head back to 🔊 **Screen 1**! 🍿🎬✨"
        )
    except asyncio.CancelledError:
        pass

async def handle_preset(request):
    global INTERMISSION_TASK, INTERMISSION_ENDS_AT
    data = await request.json()
    preset_type = data.get("type")
    movie = data.get("movie", "").strip()
    guild = client.get_guild(GUILD_ID)
    if not guild:
        return web.json_response({"error": "Guild not found."}, status=404)

    schedule_ch = discord.utils.get(guild.text_channels, name="schedule") or guild.text_channels[0]

    if preset_type == "now_showing":
        title = movie or "Tonight's Feature"
        meta_entry = load_meta().get(title.lower(), {})
        if meta_entry.get("description") or meta_entry.get("poster"):
            embed = discord.Embed(
                title=f"🎬 NOW SHOWING: {meta_entry.get('title', title)}",
                description=meta_entry.get("description") or "Hop into 🔊 **Screen 1** and get cozy!",
                color=0x1877F2
            )
            if meta_entry.get("year"):
                embed.add_field(name="Release", value=f"{meta_entry['year']} • {meta_entry.get('type', 'movie')}", inline=True)
            if meta_entry.get("imdb_score"):
                embed.add_field(name="IMDb", value=f"⭐ {meta_entry['imdb_score']}", inline=True)
            if meta_entry.get("poster"):
                embed.set_thumbnail(url=meta_entry["poster"])
            await schedule_ch.send(
                content="🍿 <@711808326391955548> <@874479651454595182> Hop into 🔊 **Screen 1**! ✨",
                embed=embed
            )
        else:
            await schedule_ch.send(
                f"🎬 **NOW SHOWING:** **{title}** 🍿\n"
                f"Hop into 🔊 **Screen 1** and get cozy! ✨"
            )
        return web.json_response({"ok": True, "msg": f"Announced Now Showing: {title}"})

    if preset_type == "intermission":
        mins = int(data.get("minutes", 5))
        if INTERMISSION_TASK and not INTERMISSION_TASK.done():
            INTERMISSION_TASK.cancel()
        INTERMISSION_ENDS_AT = int((time.time() + mins * 60) * 1000)
        INTERMISSION_TASK = asyncio.create_task(intermission_timer_coro(mins, schedule_ch))
        await schedule_ch.send(
            f"⏸️ **INTERMISSION BREAK ({mins} mins)** 🍿🥤\n"
            f"Grab your snacks & stretch! Nailong will ping you when time is up! ⏱️"
        )
        return web.json_response({
            "ok": True,
            "msg": f"Started {mins}-min intermission timer!",
            "ends_at": INTERMISSION_ENDS_AT
        })

    if preset_type == "ping_night":
        await schedule_ch.send(
            "🎟️ **MOVIE NIGHT CALL!** <@711808326391955548> <@874479651454595182>\n"
            "Get your snacks ready in `#concessions` and join 🔊 **Screen 1**! 🍿✨"
        )
        return web.json_response({"ok": True, "msg": "Pinged Kier & mishii!"})

    return web.json_response({"error": "Unknown preset."}, status=400)

async def handle_review(request):
    data = await request.json()
    movie = data.get("movie", "").strip()
    reviewer = data.get("reviewer", "mishii").strip()
    rating = data.get("rating", "").strip()
    scene = data.get("scene", "").strip()
    notes = data.get("notes", "").strip()

    if not movie or not rating:
        return web.json_response({"error": "Movie and rating are required."}, status=400)

    guild = client.get_guild(GUILD_ID)
    ch = discord.utils.get(guild.text_channels, name="reviews-and-ratings") or guild.text_channels[0]

    embed = discord.Embed(
        title=f"⭐ Review: {movie}",
        color=0xF5C518
    )
    embed.add_field(name="Reviewer", value=reviewer, inline=True)
    embed.add_field(name="Rating", value=f"**{rating}/10**", inline=True)
    if scene:
        embed.add_field(name="Favorite Scene", value=scene, inline=False)
    if notes:
        embed.add_field(name="Quick Review", value=notes, inline=False)

    sent = await ch.send(embed=embed)
    await sent.add_reaction("⭐")
    await sent.add_reaction("❤️")
    return web.json_response({"ok": True, "channel": ch.name})

async def handle_movie_search(request):
    q = request.query.get("q", "").strip()
    results = await fetch_imdb_suggestions(q, limit=6)
    if results:
        jw = await fetch_justwatch_details(results[0].get("title") or q)
        if jw:
            results[0] = {**results[0], **{k: v for k, v in jw.items() if v}}
    return web.json_response({"results": results})

async def handle_get_schedule(request):
    items = sorted(load_schedule(), key=lambda x: (x.get("date", ""), x.get("time", "")))
    return web.json_response({"schedule": items})

async def handle_add_schedule(request):
    data = await request.json()
    date_str = data.get("date", "").strip()
    time_str = data.get("time", "21:00").strip() or "21:00"
    movie = data.get("movie", "").strip()
    notes = data.get("notes", "").strip()
    post_discord = data.get("post_discord", True)

    if not date_str or not movie:
        return web.json_response({"error": "Date and movie are required."}, status=400)

    items = load_schedule()
    entry = {
        "id": uuid.uuid4().hex[:8],
        "date": date_str,
        "time": time_str,
        "movie": movie,
        "notes": notes
    }
    items.append(entry)
    items.sort(key=lambda x: (x.get("date", ""), x.get("time", "")))
    save_schedule(items)

    if post_discord:
        guild = client.get_guild(GUILD_ID)
        if guild:
            ch = discord.utils.get(guild.text_channels, name="schedule") or guild.text_channels[0]
            meta = load_meta().get(movie.lower(), {})
            embed = discord.Embed(
                title=f"📅 Scheduled Screening: {movie}",
                description=meta.get("description", "")[:220] if meta.get("description") else None,
                color=0x1877F2
            )
            embed.add_field(name="Date", value=date_str, inline=True)
            embed.add_field(name="Time", value=time_str, inline=True)
            embed.add_field(name="Screen", value="🔊 Screen 1", inline=True)
            if notes:
                embed.add_field(name="Notes", value=notes, inline=False)
            if meta.get("poster"):
                embed.set_thumbnail(url=meta["poster"])
            sent = await ch.send(content="🍿 <@711808326391955548> <@874479651454595182> New movie night scheduled!", embed=embed)
            await sent.add_reaction("🎟️")
            await sent.add_reaction("🍿")

    return web.json_response({"ok": True, "schedule": items})

async def handle_delete_schedule(request):
    data = await request.json()
    item_id = data.get("id", "").strip()
    items = [x for x in load_schedule() if x.get("id") != item_id]
    save_schedule(items)
    return web.json_response({"ok": True, "schedule": items})

async def start_web_server():
    app = web.Application(middlewares=[auth_middleware])
    app.router.add_get("/", handle_index)
    app.router.add_get("/favicon.svg", handle_favicon)
    app.router.add_get("/api/auth", handle_auth_check)
    app.router.add_post("/api/auth", handle_auth_verify)
    app.router.add_get("/api/status", handle_status)
    app.router.add_post("/api/send", handle_send)
    app.router.add_get("/api/messages", handle_messages)
    app.router.add_get("/api/watchlist", handle_get_watchlist)
    app.router.add_post("/api/watchlist", handle_add_watchlist)
    app.router.add_delete("/api/watchlist", handle_delete_watchlist)
    app.router.add_post("/api/watched", handle_mark_watched)
    app.router.add_delete("/api/watched", handle_delete_watched)
    app.router.add_post("/api/spin", handle_spin)
    app.router.add_post("/api/preset", handle_preset)
    app.router.add_post("/api/review", handle_review)
    app.router.add_get("/api/movie-search", handle_movie_search)
    app.router.add_get("/api/schedule", handle_get_schedule)
    app.router.add_post("/api/schedule", handle_add_schedule)
    app.router.add_delete("/api/schedule", handle_delete_schedule)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", WEB_PORT)
    await site.start()
    print(f"🌐 Nailong Web Control Panel running at http://localhost:{WEB_PORT}")

@client.event
async def on_ready():
    print(f"✅ Nailong is ONLINE as {client.user}!")
    print("Listening for slash commands: /pick, /list, /add")
    if not getattr(client, "_web_started", False):
        client._web_started = True
        await start_web_server()

if __name__ == "__main__":
    if TOKEN:
        client.run(TOKEN)
