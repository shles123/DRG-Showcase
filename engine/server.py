"""
FastAPI server for the DRG engine with SSE streaming logs.
"""
import sys
import json
import asyncio
import uuid
import logging
from datetime import datetime, timezone
from typing import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from dotenv import load_dotenv
from langfuse.langchain import CallbackHandler
from langfuse import get_client
from graph.builder import build_graph
from utils.logger import get_logger, setup_llm_tracer, save_crash_report
from storage.ingestor import persist_run_data
from core.system_cache import prime_system_cache
from core.config import CORS_ORIGINS, SERVER_HOST, SERVER_PORT
from core.interactions import set_langfuse_trace_id

# Note: GoogleGenAIInstrumentor disabled - manual Langfuse logging in GeminiProvider
# provides better cache token tracking with cache_read_input_tokens field

load_dotenv()
logger = get_logger(__name__)


class RunRequest(BaseModel):
    """Request body for the /run endpoint."""
    input_text: str


class SSELogHandler(logging.Handler):
    """Custom log handler that puts log records into an async queue for SSE streaming."""
    
    def __init__(self, queue: asyncio.Queue):
        super().__init__()
        self.queue = queue
        self.formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)-25s | %(message)s"
        )
    
    def emit(self, record: logging.LogRecord):
        try:
            msg = self.format(record)
            # Use call_soon_threadsafe in case emit is called from a different thread
            asyncio.get_event_loop().call_soon_threadsafe(
                self.queue.put_nowait, {"event": "log", "data": msg}
            )
        except Exception:
            self.handleError(record)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for FastAPI app."""
    logger.info("DRG Engine server starting...")
    
    # Prime the system cache at startup
    prime_system_cache()
    
    yield
    logger.info("DRG Engine server shutting down...")


app = FastAPI(
    title="DRG Engine API",
    description="API for running the DRG workflow with streaming logs",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "drg-engine"}


async def run_workflow(input_text: str, log_queue: asyncio.Queue) -> dict:
    """
    Run the DRG workflow and stream logs to the queue.
    Returns the final result or error information.
    """
    tracer, log_file_path = setup_llm_tracer()
    
    state_input = {"input_text": input_text}
    run_id = str(uuid.uuid4())
    thread_id = run_id

    # Langfuse trace_id must be 32-char lowercase hex (UUID without dashes)
    trace_id = run_id.replace("-", "")

    # Create Langfuse handler and client
    langfuse_handler = CallbackHandler()
    langfuse_client = get_client()

    # Set the trace_id in context so LLM provider can associate generations with this trace
    set_langfuse_trace_id(trace_id)

    # Add SSE handler to root logger to capture all logs
    sse_handler = SSELogHandler(log_queue)
    root_logger = logging.getLogger()
    root_logger.addHandler(sse_handler)

    logger.info(f"Initializing DRG Cycle (Run ID: {run_id})")

    final_status = "failed"
    result = None
    app_graph = None
    start_time = datetime.now(timezone.utc)

    try:
        logger.info("Starting workflow execution...")
        app_graph = build_graph()

        if hasattr(app_graph, "checkpointer") and app_graph.checkpointer:
            try:
                if hasattr(app_graph.checkpointer, "setup"):
                    await app_graph.checkpointer.setup()
                    logger.info("Redis checkpointer indices verified.")
            except Exception as e:
                logger.warning(f"Failed to setup checkpointer indices (might already exist): {e}")

        config = {
            "recursion_limit": 75,
            "configurable": {"thread_id": thread_id},
            "callbacks": [langfuse_handler],
            "metadata": {
                "langfuse_user_id": "web-user",
                "langfuse_session_id": thread_id,
                "langfuse_tags": ["web-api"]
            }
        }

        # Wrap execution in Langfuse trace context so all generations are grouped
        final_state = None
        with langfuse_client.start_as_current_observation(
            as_type="span",
            name="DRG-Workflow",
            trace_context={"trace_id": trace_id},
            input={"input_text": input_text},
            metadata={"thread_id": thread_id, "environment": "web_api"}
        ) as workflow_span:
            # Stream through the workflow
            async for state in app_graph.astream(state_input, config=config, stream_mode="values"):
                final_state = state

            # Update the span with the final output from MainState.response
            final_response = None
            if final_state and final_state.get("response"):
                final_response = final_state["response"]
                workflow_span.update(output=final_response)
            else:
                workflow_span.update(output="Workflow completed but no response generated.")

        final_status = "success"
        logger.info("Workflow completed successfully.")

        # Build result response for API
        if final_response:
            result = {
                "status": "success",
                "run_id": run_id,
                "response": final_response
            }
        else:
            result = {
                "status": "success",
                "run_id": run_id,
                "response": "Workflow completed but no response generated."
            }

    except Exception as e:
        logger.error(f"Workflow Failed: {str(e)}")
        
        if app_graph:
            try:
                last_snapshot = await app_graph.aget_state(config)
                save_crash_report(e, last_snapshot.values if last_snapshot else None)
            except Exception:
                save_crash_report(e, None)
        else:
            save_crash_report(e, None)
            
        final_status = "crashed"
        result = {
            "status": "error",
            "run_id": run_id,
            "message": f"Workflow crashed: {str(e)}. Check the Traces page for details."
        }
        
    finally:
        # Remove the SSE handler
        root_logger.removeHandler(sse_handler)

        logger.info("Starting post-run data persistence...")
        try:
            if app_graph:
                await persist_run_data(
                    run_id=run_id,
                    thread_id=thread_id,
                    log_file_path=log_file_path,
                    app=app_graph,
                    start_time=start_time,
                    end_time=datetime.now(timezone.utc),
                    status=final_status,
                    metadata={"environment": "web_api"}
                )
                logger.info("Data persistence completed.")

            langfuse = get_client()
            langfuse.flush()
            logger.info("Langfuse traces flushed.")
        except Exception as e:
            logger.error(f"Critical Error: Failed to persist run data: {e}")
        finally:
            # Clear the trace context
            set_langfuse_trace_id(None)

    return result


@app.post("/run")
async def run_engine(request: RunRequest):
    """
    Run the DRG workflow with the provided input text.
    Returns Server-Sent Events with logs and final result.
    """
    if not request.input_text or not request.input_text.strip():
        raise HTTPException(status_code=400, detail="input_text is required")
    
    log_queue: asyncio.Queue = asyncio.Queue()
    
    async def event_generator() -> AsyncGenerator[dict, None]:
        """Generate SSE events from the log queue."""
        # Start the workflow in the background
        workflow_task = asyncio.create_task(run_workflow(request.input_text, log_queue))
        
        try:
            while True:
                # Wait for log messages or check if workflow is done
                try:
                    message = await asyncio.wait_for(log_queue.get(), timeout=0.1)
                    yield message
                except asyncio.TimeoutError:
                    # Check if workflow has completed
                    if workflow_task.done():
                        # Drain remaining messages
                        while not log_queue.empty():
                            message = log_queue.get_nowait()
                            yield message
                        break
            
            # Get the final result
            result = await workflow_task
            yield {"event": "result", "data": json.dumps(result)}
            
        except Exception as e:
            yield {"event": "error", "data": json.dumps({"message": str(e)})}
    
    return EventSourceResponse(event_generator())


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=SERVER_HOST, port=SERVER_PORT)
