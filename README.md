# Nailong Movie Bot & Control Panel

Discord bot + web control panel for **mishii's movie theater**.

## Folder Structure
- `nailong_bot.py` — Discord bot (`/pick`, `/list`, `/add`) + built-in web server (`http://localhost:8080`)
- `web/index.html` — Web Control Panel UI
- `watchlist.json` — Saved movie queue
- `watchlist_meta.json` — Cached movie posters & IMDb details
- `scripts/` — One-off setup & announcement scripts

## Run
```powershell
python nailong_bot.py
```
Then open `http://localhost:8080` in your browser (or via **Simple Browser: Show** in Antigravity IDE).
