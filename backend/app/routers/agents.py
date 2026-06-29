"""Agent CRUD + heartbeat + status."""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Agent
from ..schemas import AgentCreate, AgentOut, HeartbeatIn

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("", response_model=list[AgentOut])
def list_agents(db: Session = Depends(get_db)):
    return db.query(Agent).order_by(Agent.name).all()


@router.post("", response_model=AgentOut)
def register_agent(agent: AgentCreate, db: Session = Depends(get_db)):
    existing = db.query(Agent).filter(Agent.name == agent.name).first()
    if existing:
        # Update instead of fail
        for field, val in agent.dict().items():
            setattr(existing, field, val)
        existing.last_seen = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing
    a = Agent(**agent.dict(), last_seen=datetime.utcnow())
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


@router.get("/{agent_id}", response_model=AgentOut)
def get_agent(agent_id: int, db: Session = Depends(get_db)):
    a = db.query(Agent).filter(Agent.id == agent_id).first()
    if not a:
        raise HTTPException(404, "Agent not found")
    return a


@router.delete("/{agent_id}")
def remove_agent(agent_id: int, db: Session = Depends(get_db)):
    a = db.query(Agent).filter(Agent.id == agent_id).first()
    if not a:
        raise HTTPException(404, "Agent not found")
    db.delete(a)
    db.commit()
    return {"deleted": True, "id": agent_id}


@router.post("/heartbeat")
def heartbeat(hb: HeartbeatIn, db: Session = Depends(get_db)):
    a = db.query(Agent).filter(Agent.name == hb.name).first()
    if not a:
        # Auto-register on first heartbeat
        a = Agent(name=hb.name, host=hb.metadata.get("host", "unknown"))
        db.add(a)
        db.flush()
    a.status = hb.status
    a.last_seen = datetime.utcnow()
    db.commit()
    return {"ok": True, "name": a.name, "status": a.status}


@router.get("/stats/summary")
def stats(db: Session = Depends(get_db)):
    total = db.query(Agent).count()
    online = db.query(Agent).filter(Agent.status == "online").count()
    offline = db.query(Agent).filter(Agent.status == "offline").count()
    busy = db.query(Agent).filter(Agent.status == "busy").count()
    return {
        "total": total,
        "online": online,
        "offline": offline,
        "busy": busy,
    }