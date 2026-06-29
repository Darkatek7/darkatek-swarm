"""Task queue + routing."""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
import json

from ..db import get_db
from ..models import Agent, Task
from ..models.auth import ApiKey
from ..schemas import TaskCreate, TaskOut
from ..auth import require_agent
from ..webhooks import fire_sync

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


def pick_agent(db: Session, required_skills: list[str]) -> Agent | None:
    """Find best online agent whose skills cover the request."""
    candidates = (
        db.query(Agent)
        .filter(Agent.enabled == True)  # noqa: E712
        .filter(Agent.status == "online")
        .all()
    )
    if not required_skills:
        return candidates[0] if candidates else None
    # Score by overlap
    scored = []
    for a in candidates:
        skills = set(a.skills or [])
        overlap = len(skills.intersection(required_skills))
        if overlap > 0:
            scored.append((overlap, a))
    if not scored:
        return None
    scored.sort(key=lambda x: -x[0])
    return scored[0][1]


@router.get("", response_model=list[TaskOut])
def list_tasks(status: str | None = None, limit: int = 100, db: Session = Depends(get_db)):
    q = db.query(Task).order_by(Task.created_at.desc())
    if status:
        q = q.filter(Task.status == status)
    return q.limit(limit).all()


@router.post("", response_model=TaskOut)
def create_task(
    task: TaskCreate,
    db: Session = Depends(get_db),
    api_key: ApiKey | None = Depends(require_agent),
):
    agent = pick_agent(db, task.required_skills)
    t = Task(
        title=task.title,
        description=task.description,
        priority=task.priority,
        required_skills=task.required_skills,
        payload=task.payload,
        agent_id=agent.id if agent else None,
        status="queued",
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    fire_sync(
        "task_dispatched",
        title="Task Dispatched",
        emoji="📋",
        task_id=t.id,
        priority=t.priority,
        title_field=t.title,
        agent=agent.name if agent else "unassigned",
    )
    return t


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(404, "Task not found")
    return t


@router.post("/{task_id}/claim")
def claim_task(task_id: int, agent_name: str, db: Session = Depends(get_db)):
    """Agent claims a task to start working on it."""
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(404, "Task not found")
    if t.status not in ("queued",):
        raise HTTPException(400, f"Task not claimable, status={t.status}")
    a = db.query(Agent).filter(Agent.name == agent_name).first()
    if not a:
        raise HTTPException(404, "Agent not registered")
    t.agent_id = a.id
    t.status = "running"
    t.started_at = datetime.utcnow()
    a.status = "busy"
    db.commit()
    return {"ok": True, "task_id": t.id, "agent": a.name}


@router.post("/{task_id}/complete")
def complete_task(
    task_id: int,
    result: str = "",
    error: str = "",
    success: bool = True,
    db: Session = Depends(get_db),
):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(404, "Task not found")
    t.status = "done" if success else "failed"
    t.result = result
    t.error = error
    t.finished_at = datetime.utcnow()
    if t.agent:
        t.agent.status = "online"
    db.commit()
    fire_sync(
        "task_done" if success else "task_failed",
        title=f"Task {'Done' if success else 'Failed'}",
        emoji="✅" if success else "❌",
        task_id=t.id,
        title_field=t.title,
        agent=t.agent.name if t.agent else "?",
        priority=t.priority,
        ping_here=not success,
    )
    return {"ok": True, "status": t.status}


@router.get("/stats/summary")
def stats(db: Session = Depends(get_db)):
    total = db.query(Task).count()
    queued = db.query(Task).filter(Task.status == "queued").count()
    running = db.query(Task).filter(Task.status == "running").count()
    done = db.query(Task).filter(Task.status == "done").count()
    failed = db.query(Task).filter(Task.status == "failed").count()
    return {
        "total": total,
        "queued": queued,
        "running": running,
        "done": done,
        "failed": failed,
    }