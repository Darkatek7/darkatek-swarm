"""API Key model + auth helpers."""
import secrets
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from . import Base


def generate_key(prefix: str = "sk") -> str:
    """Generate a secure API key with prefix."""
    return f"{prefix}_{secrets.token_urlsafe(32)}"


class ApiKey(Base):
    """API key for an agent or admin."""

    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True)
    key = Column(String(80), nullable=False, unique=True)
    name = Column(String(120), nullable=False)  # agent name or "admin"
    role = Column(String(20), default="agent")  # agent, admin
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=True)
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used = Column(DateTime, nullable=True)

    agent = relationship("Agent")

    def to_dict(self):
        return {
            "id": self.id,
            "key": self.key,
            "name": self.name,
            "role": self.role,
            "agent_id": self.agent_id,
            "enabled": self.enabled,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_used": self.last_used.isoformat() if self.last_used else None,
        }