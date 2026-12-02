# Nailong Movie Bot & Control Panel

Discord bot + serverless web control panel for **mishii & Kier's movie nights**.

## Folder Structure
- `api/index.py` — Vercel Python Serverless API (Discord REST API v10 + Upstash Redis persistence)
- `public/index.html` — Web Control Panel UI (served statically on Vercel & locally)
- `nailong_bot.py` — Local Discord bot (`/pick`, `/list`, `/add`) + local web server
- `watchlist.json`, `watchlist_meta.json`, `watched.json`, `schedule.json` — Seed/local data
- `vercel.json` — Routes `/api/*` to `api/index.py`
- `scripts/` — One-off setup & announcement scripts

## Deploy to Vercel
1. Push this repo to GitHub.
2. Import the repo in [Vercel](https://vercel.com/new).
3. *(Recommended for persistent Watchlist/Calendar/Watched data)* Add an **Upstash Redis** integration from the Vercel Marketplace (sets `UPSTASH_REDIS_REST_URL` & `UPSTASH_REDIS_REST_TOKEN` or `KV_REST_API_URL` & `KV_REST_API_TOKEN`).
4. Add Environment Variables in Vercel Project Settings:
   - `DISCORD_BOT_TOKEN`
   - `DISCORD_GUILD_ID`
   - `WEB_PASSCODE` *(optional passcode lock so only you & mishii can use the panel)*
5. Deploy!

## Run Locally
```powershell
python nailong_bot.py
```
Then open `http://localhost:8080`.
