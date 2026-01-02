import json
import logging
import uuid
from datetime import datetime
from typing import List, Any, Dict, Optional
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession
from storage.models import AgentRun, LLMTrace, StateSnapshot, RunStatus
from storage.database import AsyncSessionLocal
from utils.logger import get_logger, custom_encoder

logger = get_logger(__name__)

async def persist_run_data(
    run_id: str,
    thread_id: str,
    log_file_path: Path, 
    app: Any,
    start_time: datetime,
    end_time: datetime,
    status: str = "success",
    metadata: Dict = None
) -> bool:
    """
    Reads the JSONL log file and in-memory state history, then persists everything 
    to PostgreSQL in a SINGLE ATOMIC TRANSACTION.
    """
    if metadata is None:
        metadata = {}

    logger.info(f"Starting batch ingestion for run_id={run_id}")

    # 1. Fetch OFFICIAL History from Redis
    orm_snapshots = []
    config = {"configurable": {"thread_id": thread_id}}
    run_uuid = uuid.UUID(run_id)
    
    try:
        raw_history = []
        async for snapshot in app.aget_state_history(config):
            raw_history.append(snapshot)
        
        # Chronological order: 0 is the start of the run
        raw_history.reverse() 
        

        for i, snap in enumerate(raw_history):
            # 1. Skip snapshots that contain no data to keep your DB clean
            if not snap.values:
                continue

            state_data = json.loads(json.dumps(snap.values, default=custom_encoder))
            checkpoint_id = snap.config.get("configurable", {}).get("checkpoint_id")
            step = snap.metadata.get("step")
       
            orm_snapshots.append(StateSnapshot(
                run_id=run_uuid,
                step_order=step,
                timestamp=datetime.fromisoformat(snap.created_at),
                state_data=state_data,
                checkpoint_id=checkpoint_id
            ))
    except Exception as e:
        logger.error(f"Failed to fetch state history from Redis: {e}")
        return False

    # 2. Parse Log File for Traces
    traces_data = []
    if log_file_path and log_file_path.exists():
        with open(log_file_path, 'r', encoding='utf-8') as f:
            for line in f:
                try:
                    traces_data.append(json.loads(line))
                except: continue
    
    
    
    # 3. Correlation Logic (Traces to Snapshots)
    snapshot_map = {s.step_order: s.checkpoint_id for s in orm_snapshots}

    orm_traces = []
    total_tokens_count = 0
    for t in traces_data:
        metrics = t.get("metrics", {})
        total_tokens_count += metrics.get("total_tokens", 0)
        interaction = t.get("interaction", {})

        checkpoint_id = snapshot_map.get(t.get("step_order"))
    
        orm_traces.append(LLMTrace(
             run_id=run_uuid,
             timestamp=datetime.fromisoformat(t["timestamp"]),
             node_name=t.get("canonical_node"),
             checkpoint_id=checkpoint_id,
             node_type=t.get("node"),
             subskill=t.get("subskill"),
             model=t.get("model"),
             latency_ms=int(t.get("latency_sec", 0) * 1000),
             input_tokens=metrics.get("input_tokens", 0),
             output_tokens=metrics.get("output_tokens", 0),
             cached_tokens=metrics.get("cache_read", 0),
             messages=[interaction.get("input")] if interaction.get("input") else [],
             response_data={"output": interaction.get("output")}
        ))

    agent_run = AgentRun(
        run_id=run_uuid,
        thread_id=thread_id,
        start_time=start_time,
        end_time=end_time,
        status=RunStatus.SUCCESS if status == "success" else RunStatus.CRASHED,
        total_tokens=total_tokens_count,
        metadata_info=metadata
    )
    
    # 4. Atomic Transaction
    async with AsyncSessionLocal() as session:
        async with session.begin():
            existing_run = await session.get(AgentRun, run_uuid)
            if existing_run:
                logger.warning(f"Run {run_id} exists. Skipping.")
                return True
            session.add(agent_run)
            session.add_all(orm_traces)
            session.add_all(orm_snapshots)
            
            logger.info(f"Persisted {len(orm_traces)} traces and {len(orm_snapshots)} snapshots.")
    
    return True
