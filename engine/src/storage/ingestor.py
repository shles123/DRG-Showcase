import json
import logging
import uuid
from datetime import datetime
from typing import List, Any, Dict, Optional
from pathlib import Path

import httpx
from core.config import BACKEND_API_URL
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
    Reads the JSONL log file and in-memory state history, then POSTs everything 
    to the Backend API for persistence.
    """
    if metadata is None:
        metadata = {}

    logger.info(f"Starting batch ingestion for run_id={run_id} via API")

    config = {"configurable": {"thread_id": thread_id}}
    
    try:
        raw_history = []
        async for snapshot in app.aget_state_history(config):
            raw_history.append(snapshot)
        
        # Chronological order: 0 is the start of the run
        raw_history.reverse() 
        
        snapshots_payload = []

        for i, snap in enumerate(raw_history):
            # 1. Skip snapshots that contain no data to keep your DB clean
            if not snap.values:
                continue

            state_data = json.loads(json.dumps(snap.values, default=custom_encoder))
            checkpoint_id = snap.config.get("configurable", {}).get("checkpoint_id")
            step = snap.metadata.get("step")
       
            snapshots_payload.append({
                "snapshot_id": str(uuid.uuid4()),
                "run_id": run_id,
                "step_order": step,
                "timestamp": datetime.fromisoformat(snap.created_at).isoformat(),
                "state_data": state_data,
                "checkpoint_id": checkpoint_id
            })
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
                except Exception: continue
    
    
    # 3. Correlation Logic (Traces to Snapshots)
    snapshot_map = {s["step_order"]: s["checkpoint_id"] for s in snapshots_payload}

    traces_payload = []
    total_tokens_count = 0
    for t in traces_data:
        metrics = t.get("metrics", {})
        total_tokens_count += metrics.get("total_tokens", 0)
        interaction = t.get("interaction", {})

        checkpoint_id = snapshot_map.get(t.get("step_order"))
        
        timestamp_str = t["timestamp"]
        # Ensure timestamp is ISO string
        if isinstance(timestamp_str, str):
             # Validate/Normalize if needed, but usually log files have ISO
             pass

        traces_payload.append({
             "trace_id": str(uuid.uuid4()),
             "run_id": run_id,
             "timestamp": timestamp_str,
             "node_name": t.get("cur_expert") or t.get("expert"),  # Handle both field names
             "checkpoint_id": checkpoint_id,
             "node_type": t.get("node"),
             "subskill": t.get("subskill"),
             "model": t.get("model"),
             "latency_ms": int(t.get("latency_sec", 0) * 1000),
             # Use normalized field names from log_interaction
             "input_tokens": metrics.get("prompt_tokens", 0),
             "output_tokens": metrics.get("completion_tokens", 0),
             "cached_tokens": metrics.get("cached_tokens", 0),
             "messages": [interaction.get("input")] if interaction.get("input") else [],
             "response_data": {"output": interaction.get("output")}
        })

    payload = {
        "run_id": run_id,
        "thread_id": thread_id,
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat() if end_time else None,
        "status": status,  # "success", "failed", "crashed"
        "total_tokens": total_tokens_count,
        "metadata_info": metadata,
        "traces": traces_payload,
        "snapshots": snapshots_payload
    }
    
    # 4. Send to Backend
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{BACKEND_API_URL}/api/telemetry/run", 
                json=payload, 
                timeout=30.0
            )
            resp.raise_for_status()
            logger.info(f"Successfully persisted run {run_id} via API.")
            return True
            
    except Exception as e:
        logger.error(f"Failed to persist run data via API: {e}")
        # Could implement a fallback to save to disk as 'failed_upload_{run_id}.json' here
        return False
