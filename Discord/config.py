# Copyright (c) 2026 Quello. All rights reserved.
import os

TOKEN = os.getenv("DISCORD_TOKEN", "")

DATABASE = os.getenv("DATABASE", "qotd.db")

BOT_OWNER_ID = int(os.getenv("BOT_OWNER_ID", "981488941662371880"))

APP_VERSION = os.getenv("APP_VERSION", "Pre-Full Release v4.836.27.5.3")

BACKUP_DIR = os.getenv("BACKUP_DIR", "")

# ---------------------------------------------------------------------------
# Web dashboard (optional). The API starts only when the OAuth secret and the
# session secret are both set; without them the bot behaves exactly as before.
# ---------------------------------------------------------------------------
DISCORD_CLIENT_ID = os.getenv("DISCORD_CLIENT_ID", "1548745092586676246")
DISCORD_CLIENT_SECRET = os.getenv("DISCORD_CLIENT_SECRET", "")
DASHBOARD_SESSION_SECRET = os.getenv("DASHBOARD_SESSION_SECRET", "")

# Public HTTPS address of this API (for example the Cloudflare Tunnel hostname).
DASHBOARD_PUBLIC_URL = os.getenv("DASHBOARD_PUBLIC_URL", "").rstrip("/")
# Where the website lives (GitHub Pages). Used for redirects and CORS.
DASHBOARD_SITE_URL = os.getenv(
    "DASHBOARD_SITE_URL", "https://rbxarty.github.io/Quello"
).rstrip("/")

def dashboard_guild_url(guild_id) -> str:
    """Deep link to a server's page on the website dashboard."""
    return f"{DASHBOARD_SITE_URL}/dashboard.html#g={guild_id}"


DASHBOARD_HOST = os.getenv("DASHBOARD_HOST", "127.0.0.1")
DASHBOARD_PORT = int(os.getenv("DASHBOARD_PORT", "8080"))
DASHBOARD_SESSION_DAYS = int(os.getenv("DASHBOARD_SESSION_DAYS", "7"))

DASHBOARD_ENABLED = bool(
    DISCORD_CLIENT_SECRET and DASHBOARD_SESSION_SECRET and DASHBOARD_PUBLIC_URL
)
