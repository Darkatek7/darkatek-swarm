"""API Key CRUD endpoints (admin only)."""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..db import get_db
from ..models.auth import ApiKey, generate_key
from ..auth import require_admin

router = APIRouter(prefix="/api/keys", tags=["keys"], dependencies=[Depends(require_admin)])


class KeyIssue(BaseModel):
    name: str
    role: str = "agent"
    agent_id: int | None = None


class KeyOut(BaseModel):
    id: int
    key: str
    name: str
    role: str
    agent_id: int | None
    enabled: bool
    created_at: datetime | None
    last_used: datetime | None

    class Config:
        from_attributes = True


@router.get("", response_model=list[KeyOut])
def list_keys(db: Session = Depends(get_db)):
    return db.query(ApiKey).order_by(ApiKey.created_at.desc()).all()


@router.post("", response_model=KeyOut)
def issue_key(body: KeyIssue, db: Session = Depends(get_db)):
    if body.role not in ("agent", "admin"):
        raise HTTPException(400, "role must be 'agent' or 'admin'")
    key = ApiKey(
        key=generate_key("sk" if body.role == "agent" else "sk_admin"),
        name=body.name,
        role=body.role,
        agent_id=body.agent_id,
    )
    db.add(key)
    db.commit()
    db.refresh(key)
    return key


@router.delete("/{key_id}")
def revoke_key(key_id: int, db: Session = Depends(get_db)):
    k = db.query(ApiKey).filter(ApiKey.id == key_id).first()
    if not k:
        raise HTTPException(404, "Key not found")
    db.delete(k)
    db.commit()
    return {"deleted": True, "id": key_id}


@router.post("/{key_id}/disable")
def disable_key(key_id: int, db: Session = Depends(get_db)):
    k = db.query(ApiKey).filter(ApiKey.id == key_id).first()
    if not k:
        raise HTTPException(404, "Key not found")
    k.enabled = False
    db.commit()
    return {"ok": True, "id": k.id, "enabled": False}