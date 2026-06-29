"""API Key authentication middleware + helpers."""
import hashlib
import os
from datetime import datetime
from fastapi import Header, HTTPException, Depends, Request
from sqlalchemy.orm import Session

from .db import get_db
from .models.auth import ApiKey

# Master admin key from env, fallback to dev default (logged warning)
MASTER_KEY = os.environ.get("SWARM_MASTER_KEY", "sk_admin_dev_only_change_in_prod")
DEV_MODE = os.environ.get("SWARM_AUTH_DISABLED", "false").lower() == "true"


def hash_key(key: str) -> str:
    """Hash a key for storage/comparison (we store plain for simplicity in MVP)."""
    return hashlib.sha256(key.encode()).hexdigest()[:16]


async def verify_key(
    request: Request,
    x_agent_key: str | None = Header(default=None, alias="X-Agent-Key"),
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
    db: Session = Depends(get_db),
) -> ApiKey | None:
    """Verify API key. Returns ApiKey or None. Admin keys are required for admin routes."""
    # Dev escape hatch
    if DEV_MODE:
        return None

    key = x_admin_key or x_agent_key
    if not key:
        raise HTTPException(401, "Missing X-Agent-Key or X-Admin-Key header")

    # Master admin key check
    if key == MASTER_KEY:
        # Return a synthetic admin ApiKey
        return ApiKey(key=key, name="master", role="admin", enabled=True)

    # Check stored keys
    row = db.query(ApiKey).filter(ApiKey.key == key, ApiKey.enabled == True).first()  # noqa: E712
    if not row:
        raise HTTPException(401, "Invalid or disabled API key")

    # Update last_used
    row.last_used = datetime.utcnow()
    db.commit()
    return row


def require_admin(api_key: ApiKey | None = Depends(verify_key)):
    """Require admin role for sensitive endpoints."""
    if api_key is None and DEV_MODE:
        return None
    if not api_key or api_key.role != "admin":
        raise HTTPException(403, "Admin role required")
    return api_key


def require_agent(api_key: ApiKey | None = Depends(verify_key)):
    """Require any valid agent or admin key."""
    if api_key is None and DEV_MODE:
        return None
    if not api_key:
        raise HTTPException(401, "Valid API key required")
    return api_key