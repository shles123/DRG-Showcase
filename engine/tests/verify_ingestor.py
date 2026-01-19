import asyncio
import sys
import os
from pathlib import Path
from datetime import datetime, timezone
import json
from unittest.mock import MagicMock, AsyncMock, patch

# Add engine/src to sys.path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Set dummy env vars for config.py to load successfuly (Must be before importing ingestor)
os.environ['OPENAI_API_KEY'] = 'dummy'
os.environ['GOOGLE_API_KEY'] = 'dummy'
os.environ['TAVILY_API_KEY'] = 'dummy'
os.environ['LANGSMITH_API_KEY'] = 'dummy'
os.environ['LANGFUSE_PUBLIC_KEY'] = 'dummy'
os.environ['LANGFUSE_SECRET_KEY'] = 'dummy'
os.environ['LANGFUSE_BASE_URL'] = 'dummy'
os.environ['REDIS_URL'] = 'dummy'
os.environ['DATABASE_URL'] = 'dummy'
os.environ['BACKEND_API_URL'] = 'http://mock-backend'

from storage.ingestor import persist_run_data

# Mock classes for StateSnapshot
class MockSnapshot:
    def __init__(self, values, config, metadata, created_at):
        self.values = values
        self.config = config
        self.metadata = metadata
        self.created_at = created_at


async def mock_aget_state_history(config):
    # Yield some mock snapshots
    yield MockSnapshot(
        values={"some": "state"},
        config={"configurable": {"checkpoint_id": "cp_2"}},
        metadata={"step": 2},
        created_at=datetime.now(timezone.utc).isoformat()
    )
    yield MockSnapshot(
        values={"some": "initial_state"},
        config={"configurable": {"checkpoint_id": "cp_1"}},
        metadata={"step": 1},
        created_at=datetime.now(timezone.utc).isoformat()
    )

async def run_verification():
    print("Verifying persist_run_data...")

    # Mock parameters
    run_id = "test-run-id"
    thread_id = "test-thread-id"
    log_file_path = Path("dummy.jsonl")
    
    # Mock App
    app = MagicMock()
    app.aget_state_history = mock_aget_state_history

    start_time = datetime.now(timezone.utc)
    end_time = datetime.now(timezone.utc)

    # Mock httpx.AsyncClient
    with patch("httpx.AsyncClient") as MockClient:
        mock_client_instance = AsyncMock()
        MockClient.return_value.__aenter__.return_value = mock_client_instance
        mock_client_instance.post.return_value.status_code = 200

        # Execute
        result = await persist_run_data(
            run_id=run_id,
            thread_id=thread_id,
            log_file_path=log_file_path,
            app=app,
            start_time=start_time,
            end_time=end_time
        )

        if result:
            print("SUCCESS: persist_run_data returned True")
            
            # Verify call args
            call_args = mock_client_instance.post.call_args
            if call_args:
                url, kwargs = call_args
                payload = kwargs.get('json')
                print(f"URL: {url[0] if url else 'N/A'}")
                print(f"Payload keys: {list(payload.keys())}")
                if len(payload['snapshots']) == 2:
                    print("SUCCESS: Correct number of snapshots in payload")
                else:
                    print(f"FAILURE: Expected 2 snapshots, got {len(payload['snapshots'])}")
            else:
                print("FAILURE: client.post was not called")
        else:
            print("FAILURE: persist_run_data returned False")

if __name__ == "__main__":
    asyncio.run(run_verification())
