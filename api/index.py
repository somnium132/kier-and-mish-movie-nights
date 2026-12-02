import os
import json
import uuid
import random
import datetime
import urllib.request
import urllib.parse
import urllib.error
from http.server import BaseHTTPRequestHandler

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISCORD_API = "https://discord.com/api/v10"
TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
GUILD_ID = os.environ.get("DISCORD_GUILD_ID", "").strip()
WEB_PASSCODE = os.environ.get("WEB_PASSCODE", "").strip()

REDIS_URL = (os.environ.get("UPSTASH_REDIS_REST_URL") or os.environ.get("KV_REST_API_URL") or "").rstrip("/")
REDIS_TOKEN = (os.environ.get("UPSTASH_REDIS_REST_TOKEN") or os.environ.get("KV_REST_API_TOKEN") or "").strip()

MENTION_MAP = {
    "@mishii": "<@874479651454595182>",
    "@Kier": "<@711808326391955548>",
    "@kier": "<@711808326391955548>",
}

def format_mentions(text):
    for k, v in MENTION_MAP.items():
        text = text.replace(k, v)
    return text

# --- Storage (Upstash Redis REST with /tmp + repo seed fallback) ---
def _seed_from_repo(filename, default):
    path = os.path.join(BASE_DIR, filename)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default

def _redis_cmd(args):
    req = urllib.request.Request(
        REDIS_URL,
        data=json.dumps(args).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {REDIS_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=6) as resp:
        return json.loads(resp.read().decode("utf-8"))

def store_get(key, filename, default):
    if REDIS_URL and REDIS_TOKEN:
        try:
            res = _redis_cmd(["GET", f"nailong:{key}"])
            val = res.get("result")
            if val is not None:
                return json.loads(val)
            seeded = _seed_from_repo(filename, default)
            _redis_cmd(["SET", f"nailong:{key}", json.dumps(seeded, ensure_ascii=False)])
            return seeded
        except Exception as e:
            print(f"Redis get error ({key}): {e}")

    tmp_path = os.path.join("/tmp", f"nailong_{filename}")
    if os.path.exists(tmp_path):
        try:
            with open(tmp_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return _seed_from_repo(filename, default)

def store_set(key, filename, value):
    if REDIS_URL and REDIS_TOKEN:
        try:
            _redis_cmd(["SET", f"nailong:{key}", json.dumps(value, ensure_ascii=False)])
            return
        except Exception as e:
            print(f"Redis set error ({key}): {e}")

    tmp_path = os.path.join("/tmp", f"nailong_{filename}")
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(value, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

# --- Discord REST API v10 ---
def discord_req(method, path, payload=None):
    if not TOKEN:
        raise RuntimeError("Missing DISCORD_BOT_TOKEN")
    headers = {
        "Authorization": f"Bot {TOKEN}",
        "User-Agent": "DiscordBot (https://github.com/somnium132/kier-and-mish-movie-nights, 1.0)",
        "Content-Type": "application/json",
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(f"{DISCORD_API}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=8) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}

def discord_react(channel_id, msg_id, emoji):
    try:
        enc = urllib.parse.quote(emoji)
        discord_req("PUT", f"/channels/{channel_id}/messages/{msg_id}/reactions/{enc}/@me")
    except Exception:
        pass

def get_text_channels():
    if not GUILD_ID:
        return []
    chs = discord_req("GET", f"/guilds/{GUILD_ID}/channels")
    text_chs = [c for c in chs if c.get("type") == 0]
    text_chs.sort(key=lambda c: c.get("position", 0))
    return text_chs

def find_channel_id(name, fallback_chs=None):
    chs = fallback_chs if fallback_chs is not None else get_text_channels()
    for c in chs:
        if c.get("name") == name:
            return c.get("id"), c.get("name")
    if chs:
        return chs[0].get("id"), chs[0].get("name")
    return None, None

# --- Movie Metadata Lookup (IMDb + JustWatch) ---
def fetch_imdb_suggestions(q, limit=6):
    q = q.strip()
    if len(q) < 2:
        return []
    first_char = q[0].lower() if q[0].isalpha() else "x"
    encoded = urllib.parse.quote(q.lower())
    url = f"https://v3.sg.media-imdb.com/suggestion/{first_char}/{encoded}.json"
    results = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=7) as resp:
            data = json.loads(resp.read().decode("utf-8"))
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
                    "imdb_url": f"https://www.imdb.com/title/{imdb_id}/",
                })
                if len(results) >= limit:
                    break
    except Exception as e:
        print(f"IMDb error: {e}")
    return results

def fetch_justwatch_details(title):
    q = title.strip()
    if len(q) < 2:
        return {}
    gql = """query($q: String!) {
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
    }"""
    try:
        req = urllib.request.Request(
            "https://apis.justwatch.com/graphql",
            data=json.dumps({"query": gql, "variables": {"q": q}}).encode("utf-8"),
            headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=7) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            edges = (data.get("data") or {}).get("popularTitles", {}).get("edges", [])
            if edges:
                c = edges[0]["node"]["content"] or {}
                genres = [g.get("translation") for g in (c.get("genres") or []) if g.get("translation")]
                return {
                    "description": (c.get("shortDescription") or "").strip(),
                    "runtime": c.get("runtime") or 0,
                    "genres": genres,
                    "imdb_score": (c.get("scoring") or {}).get("imdbScore"),
                }
    except Exception as e:
        print(f"JustWatch error: {e}")
    return {}

def enrich_movie_entry(title, existing=None):
    entry = dict(existing or {})
    changed = False
    if not entry.get("poster"):
        hits = fetch_imdb_suggestions(title, limit=1)
        if hits:
            sug = entry.get("suggested_by", "")
            entry.update(hits[0])
            if sug:
                entry["suggested_by"] = sug
            changed = True
    if not entry.get("description"):
        jw = fetch_justwatch_details(entry.get("title") or title)
        for k, v in jw.items():
            if v:
                entry[k] = v
                changed = True
    return entry, changed

# --- HTTP Handler ---
class handler(BaseHTTPRequestHandler):
    def _send_json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw else {}

    def _parse_req(self):
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        path = (qs.get("__path") or [parsed.path])[0]
        return path, qs

    def _check_auth(self, path):
        if not WEB_PASSCODE or path == "/api/auth":
            return True
        return self.headers.get("X-Passcode", "").strip() == WEB_PASSCODE

    def do_GET(self):
        path, qs = self._parse_req()

        if not self._check_auth(path):
            return self._send_json(401, {"error": "Unauthorized"})

        if path == "/api/auth":
            return self._send_json(200, {"required": bool(WEB_PASSCODE)})

        if path == "/api/status":
            try:
                chs = get_text_channels()
                bot = discord_req("GET", "/users/@me")
                return self._send_json(200, {
                    "ready": True,
                    "bot_name": bot.get("username", "Nailong"),
                    "channels": [{"id": str(c["id"]), "name": c["name"]} for c in chs],
                    "intermission_ends_at": 0,
                })
            except Exception as e:
                return self._send_json(200, {"ready": False, "bot_name": "Nailong", "channels": [], "error": str(e)})

        if path == "/api/messages":
            ch_id = (qs.get("channel_id") or [""])[0]
            if not ch_id:
                return self._send_json(200, {"messages": []})
            try:
                raw_msgs = discord_req("GET", f"/channels/{ch_id}/messages?limit=8")
                msgs = []
                for m in reversed(raw_msgs):
                    ts = m.get("timestamp", "")
                    hhmm = ts[11:16] if len(ts) >= 16 else ""
                    author = (m.get("author") or {}).get("global_name") or (m.get("author") or {}).get("username", "User")
                    content = m.get("content") or ("[Embed]" if m.get("embeds") else "[Attachment]")
                    msgs.append({"author": author, "content": content, "time": hhmm})
                return self._send_json(200, {"messages": msgs})
            except Exception:
                return self._send_json(200, {"messages": []})

        if path == "/api/watchlist":
            movies = store_get("watchlist", "watchlist.json", [])
            meta = store_get("meta", "watchlist_meta.json", {})
            watched = store_get("watched", "watched.json", [])
            all_titles = list(dict.fromkeys(movies + [w.get("title", "") for w in watched if w.get("title")]))
            updated = False
            for m in all_titles:
                if not meta.get(m.lower(), {}).get("poster") or not meta.get(m.lower(), {}).get("description"):
                    entry, changed = enrich_movie_entry(m, meta.get(m.lower()))
                    if changed and entry:
                        meta[m.lower()] = entry
                        updated = True
            if updated:
                store_set("meta", "watchlist_meta.json", meta)
            details = {m: meta.get(m.lower(), {}) for m in all_titles}
            return self._send_json(200, {"movies": movies, "details": details, "watched": watched})

        if path == "/api/movie-search":
            q = (qs.get("q") or [""])[0].strip()
            results = fetch_imdb_suggestions(q, limit=6)
            if results:
                jw = fetch_justwatch_details(results[0].get("title") or q)
                if jw:
                    results[0] = {**results[0], **{k: v for k, v in jw.items() if v}}
            return self._send_json(200, {"results": results})

        if path == "/api/schedule":
            items = sorted(store_get("schedule", "schedule.json", []), key=lambda x: (x.get("date", ""), x.get("time", "")))
            return self._send_json(200, {"schedule": items})

        return self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        path, _ = self._parse_req()
        if not self._check_auth(path):
            return self._send_json(401, {"error": "Unauthorized"})

        data = self._read_json()

        if path == "/api/auth":
            if not WEB_PASSCODE or data.get("passcode", "").strip() == WEB_PASSCODE:
                return self._send_json(200, {"ok": True})
            return self._send_json(401, {"error": "Invalid passcode"})

        if path == "/api/send":
            ch_id = str(data.get("channel_id", "")).strip()
            content = format_mentions(data.get("content", "").strip())
            if not content or not ch_id:
                return self._send_json(400, {"error": "Channel and message are required."})
            discord_req("POST", f"/channels/{ch_id}/messages", {"content": content})
            chs = get_text_channels()
            ch_name = next((c["name"] for c in chs if str(c["id"]) == ch_id), "channel")
            return self._send_json(200, {"ok": True, "channel": ch_name})

        if path == "/api/watchlist":
            title = data.get("title", "").strip()
            suggested_by = data.get("suggested_by", "").strip()
            sync_discord = data.get("sync_discord", True)
            if not title:
                return self._send_json(400, {"error": "Title required."})

            movies = store_get("watchlist", "watchlist.json", [])
            meta = store_get("meta", "watchlist_meta.json", {})
            already_in = title in movies
            if not already_in:
                movies.append(title)
                store_set("watchlist", "watchlist.json", movies)

            entry, _ = enrich_movie_entry(title, meta.get(title.lower()))
            if suggested_by:
                entry["suggested_by"] = suggested_by
            if entry:
                meta[title.lower()] = entry
                store_set("meta", "watchlist_meta.json", meta)

            if sync_discord and not already_in:
                ch_id, _ = find_channel_id("to-watch")
                if ch_id:
                    fields = []
                    if entry.get("year"):
                        fields.append({"name": "Release", "value": f"{entry['year']} • {entry.get('type', 'movie')}", "inline": True})
                    if suggested_by:
                        fields.append({"name": "Suggested by", "value": f"**{suggested_by}**", "inline": True})
                    if entry.get("cast"):
                        fields.append({"name": "Starring", "value": entry["cast"], "inline": False})
                    embed = {"title": f"🍿 Added to Watchlist: {title}", "color": 0x1877F2, "fields": fields}
                    if entry.get("poster"):
                        embed["thumbnail"] = {"url": entry["poster"]}
                    sent = discord_req("POST", f"/channels/{ch_id}/messages", {"embeds": [embed]})
                    if sent.get("id"):
                        discord_react(ch_id, sent["id"], "🍿")
                        discord_react(ch_id, sent["id"], "👀")

            return self._send_json(200, {"ok": True, "movies": movies})

        if path == "/api/watched":
            title = data.get("title", "").strip()
            if not title:
                return self._send_json(400, {"error": "Title required."})
            movies = [m for m in store_get("watchlist", "watchlist.json", []) if m != title]
            store_set("watchlist", "watchlist.json", movies)
            meta = store_get("meta", "watchlist_meta.json", {})
            watched = [w for w in store_get("watched", "watched.json", []) if w.get("title", "").lower() != title.lower()]
            now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
            watched_at = data.get("watched_at", "").strip() or now.strftime("%Y-%m-%d %H:%M")
            weekday = data.get("weekday")
            if weekday is None:
                weekday = now.weekday()
            watched.append({
                "title": title,
                "watched_at": watched_at,
                "weekday": int(weekday),
                "suggested_by": meta.get(title.lower(), {}).get("suggested_by", ""),
            })
            store_set("watched", "watched.json", watched)
            return self._send_json(200, {"ok": True, "movies": movies, "watched": watched})

        if path == "/api/spin":
            ch_id, ch_name = find_channel_id("roulette-wheel")
            if not ch_id:
                ch_id = str(data.get("channel_id", "")).strip()
                ch_name = "channel"
            movies = store_get("watchlist", "watchlist.json", [])
            if not movies:
                return self._send_json(400, {"error": "Watchlist is empty!"})
            requested = data.get("picked", "").strip()
            chosen = requested if requested in movies else random.choice(movies)
            if ch_id:
                meta_entry = store_get("meta", "watchlist_meta.json", {}).get(chosen.lower(), {})
                if meta_entry.get("poster") or meta_entry.get("description"):
                    fields = []
                    if meta_entry.get("year"):
                        fields.append({"name": "Release", "value": str(meta_entry["year"]), "inline": True})
                    if meta_entry.get("imdb_score"):
                        fields.append({"name": "IMDb", "value": f"⭐ {meta_entry['imdb_score']}", "inline": True})
                    embed = {
                        "title": f"🎉 THE WHEEL HAS SPOKEN: {chosen}",
                        "description": meta_entry.get("description") or "Grab your popcorn and hop into 🔊 **Screen 1**! ✨",
                        "color": 0xF5C518,
                        "fields": fields,
                    }
                    if meta_entry.get("poster"):
                        embed["thumbnail"] = {"url": meta_entry["poster"]}
                    discord_req("POST", f"/channels/{ch_id}/messages", {
                        "content": "🎰 **Tonight's Roulette Winner!** Hop into 🔊 **Screen 1**! 🍿✨",
                        "embeds": [embed],
                    })
                else:
                    discord_req("POST", f"/channels/{ch_id}/messages", {
                        "content": f"🎉 **THE WHEEL HAS SPOKEN!** 🎬🍿\nTonight's Pick: **{chosen}**\nGrab your popcorn and hop into 🔊 **Screen 1**! ✨"
                    })
            return self._send_json(200, {"ok": True, "picked": chosen, "channel": ch_name})

        if path == "/api/preset":
            preset_type = data.get("type")
            movie = data.get("movie", "").strip()
            ch_id, _ = find_channel_id("schedule")
            if not ch_id:
                return self._send_json(404, {"error": "Schedule channel not found."})

            if preset_type == "now_showing":
                title = movie or "Tonight's Feature"
                meta_entry = store_get("meta", "watchlist_meta.json", {}).get(title.lower(), {})
                if meta_entry.get("description") or meta_entry.get("poster"):
                    fields = []
                    if meta_entry.get("year"):
                        fields.append({"name": "Release", "value": f"{meta_entry['year']} • {meta_entry.get('type', 'movie')}", "inline": True})
                    if meta_entry.get("imdb_score"):
                        fields.append({"name": "IMDb", "value": f"⭐ {meta_entry['imdb_score']}", "inline": True})
                    embed = {
                        "title": f"🎬 NOW SHOWING: {meta_entry.get('title', title)}",
                        "description": meta_entry.get("description") or "Hop into 🔊 **Screen 1** and get cozy!",
                        "color": 0x1877F2,
                        "fields": fields,
                    }
                    if meta_entry.get("poster"):
                        embed["thumbnail"] = {"url": meta_entry["poster"]}
                    discord_req("POST", f"/channels/{ch_id}/messages", {
                        "content": "🍿 <@711808326391955548> <@874479651454595182> Hop into 🔊 **Screen 1**! ✨",
                        "embeds": [embed],
                    })
                else:
                    discord_req("POST", f"/channels/{ch_id}/messages", {
                        "content": f"🎬 **NOW SHOWING:** **{title}** 🍿\nHop into 🔊 **Screen 1** and get cozy! ✨"
                    })
                return self._send_json(200, {"ok": True, "msg": f"Announced Now Showing: {title}"})

            if preset_type == "intermission":
                mins = int(data.get("minutes", 5))
                discord_req("POST", f"/channels/{ch_id}/messages", {
                    "content": f"⏸️ **INTERMISSION BREAK ({mins} mins)** 🍿🥤\nGrab your snacks & stretch! Back to 🔊 **Screen 1** soon!"
                })
                return self._send_json(200, {"ok": True, "msg": f"Announced {mins}-min intermission!"})

            if preset_type == "ping_night":
                discord_req("POST", f"/channels/{ch_id}/messages", {
                    "content": "🎟️ **MOVIE NIGHT CALL!** <@711808326391955548> <@874479651454595182>\nGet your snacks ready in `#concessions` and join 🔊 **Screen 1**! 🍿✨"
                })
                return self._send_json(200, {"ok": True, "msg": "Pinged Kier & mishii!"})

            return self._send_json(400, {"error": "Unknown preset."})

        if path == "/api/review":
            movie = data.get("movie", "").strip()
            reviewer = data.get("reviewer", "mishii").strip()
            rating = data.get("rating", "").strip()
            scene = data.get("scene", "").strip()
            notes = data.get("notes", "").strip()
            if not movie or not rating:
                return self._send_json(400, {"error": "Movie and rating are required."})

            ch_id, ch_name = find_channel_id("reviews-and-ratings")
            fields = [
                {"name": "Reviewer", "value": reviewer, "inline": True},
                {"name": "Rating", "value": f"**{rating}/10**", "inline": True},
            ]
            if scene:
                fields.append({"name": "Favorite Scene", "value": scene, "inline": False})
            if notes:
                fields.append({"name": "Quick Review", "value": notes, "inline": False})
            sent = discord_req("POST", f"/channels/{ch_id}/messages", {
                "embeds": [{"title": f"⭐ Review: {movie}", "color": 0xF5C518, "fields": fields}]
            })
            if sent.get("id"):
                discord_react(ch_id, sent["id"], "⭐")
                discord_react(ch_id, sent["id"], "❤️")
            return self._send_json(200, {"ok": True, "channel": ch_name})

        if path == "/api/schedule":
            date_str = data.get("date", "").strip()
            time_str = data.get("time", "21:00").strip() or "21:00"
            movie = data.get("movie", "").strip()
            notes = data.get("notes", "").strip()
            post_discord = data.get("post_discord", True)
            if not date_str or not movie:
                return self._send_json(400, {"error": "Date and movie are required."})

            items = store_get("schedule", "schedule.json", [])
            items.append({"id": uuid.uuid4().hex[:8], "date": date_str, "time": time_str, "movie": movie, "notes": notes})
            items.sort(key=lambda x: (x.get("date", ""), x.get("time", "")))
            store_set("schedule", "schedule.json", items)

            if post_discord:
                ch_id, _ = find_channel_id("schedule")
                if ch_id:
                    meta = store_get("meta", "watchlist_meta.json", {}).get(movie.lower(), {})
                    fields = [
                        {"name": "Date", "value": date_str, "inline": True},
                        {"name": "Time", "value": time_str, "inline": True},
                        {"name": "Screen", "value": "🔊 Screen 1", "inline": True},
                    ]
                    if notes:
                        fields.append({"name": "Notes", "value": notes, "inline": False})
                    embed = {
                        "title": f"📅 Scheduled Screening: {movie}",
                        "description": (meta.get("description", "")[:220] or None),
                        "color": 0x1877F2,
                        "fields": fields,
                    }
                    if meta.get("poster"):
                        embed["thumbnail"] = {"url": meta["poster"]}
                    sent = discord_req("POST", f"/channels/{ch_id}/messages", {
                        "content": "🍿 <@711808326391955548> <@874479651454595182> New movie night scheduled!",
                        "embeds": [embed],
                    })
                    if sent.get("id"):
                        discord_react(ch_id, sent["id"], "🎟️")
                        discord_react(ch_id, sent["id"], "🍿")

            return self._send_json(200, {"ok": True, "schedule": items})

        return self._send_json(404, {"error": "Not found"})

    def do_DELETE(self):
        path, _ = self._parse_req()
        if not self._check_auth(path):
            return self._send_json(401, {"error": "Unauthorized"})
        data = self._read_json()

        if path == "/api/watchlist":
            title = data.get("title", "").strip()
            movies = [m for m in store_get("watchlist", "watchlist.json", []) if m != title]
            store_set("watchlist", "watchlist.json", movies)
            return self._send_json(200, {"ok": True, "movies": movies})

        if path == "/api/watched":
            title = data.get("title", "").strip()
            watched = [w for w in store_get("watched", "watched.json", []) if w.get("title") != title]
            store_set("watched", "watched.json", watched)
            return self._send_json(200, {"ok": True, "watched": watched})

        if path == "/api/schedule":
            item_id = data.get("id", "").strip()
            items = [x for x in store_get("schedule", "schedule.json", []) if x.get("id") != item_id]
            store_set("schedule", "schedule.json", items)
            return self._send_json(200, {"ok": True, "schedule": items})

        return self._send_json(404, {"error": "Not found"})
