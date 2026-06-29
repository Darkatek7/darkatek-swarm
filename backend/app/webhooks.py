"""Discord webhook dispatcher for swarm events."""
import os
import logging
import httpx
from datetime import datetime
from typing import Literal

log = logging.getLogger("swarm.webhooks")

WEBHOOK_URL = os.environ.get("SWARM_DISCORD_WEBHOOK")
WEBHOOK_ENABLED_EVENTS = {
    e.strip()
    for e in os.environ.get(
        "SWARM_DISCORD_EVENTS", "task_dispatched,task_done,task_failed,agent_offline"
    ).split(",")
    if e.strip()
}

# Color palette per event type (Discord embed colors)
COLORS = {
    "task_dispatched": 0x3B82F6,   # blue
    "task_claimed":    0xEAB308,   # yellow
    "task_done":       0x22C55E,   # green
    "task_failed":     0xEF4444,   # red
    "agent_online":    0x22C55E,
    "agent_offline":   0xEF4444,
    "agent_registered": 0xF59E0B,  # amber
}


async def fire(event: str, **fields):
    """Send a Discord embed for the given event. No-op if disabled or no webhook URL."""
    if not WEBHOOK_URL:
        log.debug(f"webhook disabled (no URL), event={event}")
        return
    if event not in WEBHOOK_ENABLED_EVENTS:
        return

    color = COLORS.get(event, 0x6B7280)
    title = fields.pop("title", event.replace("_", " ").title())
    description = fields.pop("description", None)
    emoji = fields.pop("emoji", "🐂")
    ping = fields.pop("ping_here", False)

    embed = {
        "title": f"{emoji} {title}",
        "color": color,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "fields": [{"name": k.replace("_", " ").title(), "value": str(v), "inline": True} for k, v in fields.items()][:25],
    }
    if description:
        embed["description"] = description

    payload = {"embeds": [embed]}
    if ping:
        payload["content"] = "@here"

    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.post(WEBHOOK_URL, json=payload)
            if r.status_code >= 300:
                log.warning(f"webhook failed {r.status_code}: {r.text[:200]}")
    except Exception as e:
        log.warning(f"webhook exception: {e}")


# Sync wrapper for non-async contexts (DB triggers, etc.)
def fire_sync(event: str, **fields):
    """Synchronous version using requests or urllib."""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.create_task(fire(event, **fields))
        else:
            loop.run_until_complete(fire(event, **fields))
    except RuntimeError:
        # No event loop - skip
        pass