"""Pydantic schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    name: str
    host: str
    role: str = "coder"
    runtime: str = "openclaw"
    tailscale_ip: Optional[str] = None
    skills: List[str] = Field(default_factory=list)


class AgentOut(BaseModel):
    id: int
    name: str
    host: str
    role: str
    runtime: str
    tailscale_ip: Optional[str]
    skills: List[str]
    status: str
    last_seen: Optional[datetime]
    enabled: bool

    class Config:
        from_attributes = True


class TaskCreate(BaseModel):
    title: str
    description: str = ""
    priority: str = "normal"
    required_skills: List[str] = Field(default_factory=list)
    payload: dict = Field(default_factory=dict)


class TaskOut(BaseModel):
    id: int
    title: str
    description: str
    priority: str
    status: str
    required_skills: List[str]
    agent_id: Optional[int]
    agent_name: Optional[str]
    result: str
    error: str
    created_at: datetime
    started_at: Optional[datetime]
    finished_at: Optional[datetime]

    class Config:
        from_attributes = True


class HeartbeatIn(BaseModel):
    name: str
    status: str = "online"
    metadata: dict = Field(default_factory=dict)