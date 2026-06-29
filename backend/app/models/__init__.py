"""SQLAlchemy ORM models for the swarm."""
from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Boolean,
    Text,
    ForeignKey,
    JSON,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class Agent(Base):
    """A bot/agent in the swarm."""

    __tablename__ = "agents"

    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False, unique=True)
    host = Column(String(255), nullable=False)
    role = Column(String(80), nullable=False)  # coder, researcher, lead, qa, devops, pm
    runtime = Column(String(40), default="openclaw")  # openclaw, paperclip, custom
    tailscale_ip = Column(String(45), nullable=True)
    skills = Column(JSON, default=list)  # ["copytrade","research","coding"]
    status = Column(String(20), default="offline")  # online, offline, busy, error
    last_seen = Column(DateTime, default=datetime.utcnow)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    tasks = relationship("Task", back_populates="agent", cascade="all,delete")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "host": self.host,
            "role": self.role,
            "runtime": self.runtime,
            "tailscale_ip": self.tailscale_ip,
            "skills": self.skills or [],
            "status": self.status,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "enabled": self.enabled,
        }


class Task(Base):
    """A unit of work for the swarm."""

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    priority = Column(String(20), default="normal")  # low, normal, high, urgent
    status = Column(String(20), default="queued")  # queued, running, done, failed, cancelled
    required_skills = Column(JSON, default=list)
    payload = Column(JSON, default=dict)
    result = Column(Text, default="")
    error = Column(Text, default="")
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)

    agent = relationship("Agent", back_populates="tasks")

    @property
    def agent_name(self):
        return self.agent.name if self.agent else None

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority,
            "status": self.status,
            "required_skills": self.required_skills or [],
            "agent_id": self.agent_id,
            "agent_name": self.agent.name if self.agent else None,
            "result": self.result,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
        }