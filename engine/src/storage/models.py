import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, List
from sqlalchemy import Column, String, Integer, DateTime, Enum as SAEnum, ForeignKey, Float
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import enum

class Base(DeclarativeBase):
    pass

class RunStatus(str, enum.Enum):
    SUCCESS = "success"
    FAILED = "failed"
    CRASHED = "crashed"
    RUNNING = "running" # Though we batch after run, good to have

class AgentRun(Base):
    __tablename__ = "agent_runs"

    run_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    thread_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[RunStatus] = mapped_column(SAEnum(RunStatus), default=RunStatus.RUNNING)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    metadata_info: Mapped[Dict] = mapped_column(JSONB, default={}, nullable=True) # Rename to avoid metadata conflict with SQLAlchemy

    # Relationships
    traces: Mapped[List["LLMTrace"]] = relationship(back_populates="run", cascade="all, delete-orphan")
    snapshots: Mapped[List["StateSnapshot"]] = relationship(back_populates="run", cascade="all, delete-orphan")

class LLMTrace(Base):
    __tablename__ = "llm_traces"

    trace_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agent_runs.run_id"), nullable=False, index=True)
    
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    node_name: Mapped[str] = mapped_column(String, nullable=True)
    node_type: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    subskill: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    model: Mapped[str] = mapped_column(String, nullable=True)
    
    # Metrics
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cached_tokens: Mapped[int] = mapped_column(Integer, default=0)
    checkpoint_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    
    # Payload
    messages: Mapped[List[Dict]] = mapped_column(JSONB, nullable=True)
    response_data: Mapped[Dict] = mapped_column(JSONB, nullable=True)
    
    run: Mapped["AgentRun"] = relationship(back_populates="traces")

class StateSnapshot(Base):
    __tablename__ = "state_snapshots"

    snapshot_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agent_runs.run_id"), nullable=False, index=True)
    checkpoint_id: Mapped[Optional[str]] = mapped_column(String, nullable=True)

    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    state_data: Mapped[Dict] = mapped_column(JSONB, nullable=False)
    
    run: Mapped["AgentRun"] = relationship(back_populates="snapshots")
