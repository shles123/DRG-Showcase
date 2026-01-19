import sys
import argparse
import asyncio
import uuid
from datetime import datetime, timezone
from dotenv import load_dotenv
from langfuse.langchain import CallbackHandler
from langfuse import get_client, propagate_attributes
from graph.builder import build_graph
from utils.logger import get_logger, setup_llm_tracer, save_crash_report
from storage.ingestor import persist_run_data
from core.system_cache import prime_system_cache
from core.constants import ACTIVE_MODEL, DEFAULT_PROVIDER

# Note: GoogleGenAIInstrumentor disabled - manual Langfuse logging in GeminiProvider
# provides better cache token tracking with cache_read_input_tokens field

load_dotenv()
logger = get_logger(__name__)

async def main(input_text: str):
    """Main function to run the DRG application."""

    tracer, log_file_path = setup_llm_tracer()
    
    # Prime the system cache at startup
    prime_system_cache()

    
    state_input = {"input_text": input_text}
    run_id = str(uuid.uuid4())
    thread_id = run_id

    # Create Langfuse handler for LangChain callbacks
    langfuse_handler = CallbackHandler()

    logger.info(f"Initializing DRG Cycle (Run ID: {run_id})")

    final_status = "failed" # Default to failed until success

    try:
        logger.info(f"--- AI MODEL CONFIGURATION ---\n   PROVIDER: {DEFAULT_PROVIDER}\n   MODEL:    {ACTIVE_MODEL}\n--------------------------------")
        logger.info("Starting workflow execution...")
        app = build_graph()

        if hasattr(app, "checkpointer") and app.checkpointer:
            try:
                if hasattr(app.checkpointer, "setup"):
                    await app.checkpointer.setup()
                    logger.info("Redis checkpointer indices verified.")
            except Exception as e:
                logger.warning(f"Failed to setup checkpointer indices (might already exist): {e}")

        config = {
            "recursion_limit": 75,
            "configurable": {"thread_id": thread_id},
            "callbacks": [langfuse_handler],
            "metadata": {
                "langfuse_user_id": "optional-user-id", # Useful for filtering in Langfuse
                "langfuse_session_id": thread_id,       # Links all turns in a conversation
                "langfuse_tags": ["local-dev", "gemini-test"]
            }
        }

        start_time = datetime.now(timezone.utc)

        # Create a Langfuse trace with custom name "DRG-Workflow"
        # Use propagate_attributes inside to add metadata to all auto-instrumented Gemini calls
        langfuse_client = get_client()
        trace_id = run_id.replace("-", "")  # Langfuse trace_id must be 32-char lowercase hex

        final_state = None
        with langfuse_client.start_as_current_observation(
            as_type="span",
            name="DRG-Workflow",
            trace_context={"trace_id": trace_id},
            input={"input_text": input_text},
            metadata={"thread_id": thread_id, "environment": "local_dev"}
        ) as workflow_span:
            with propagate_attributes(
                session_id=thread_id,
                tags=["drg-workflow", "local-dev"],
                metadata={"run_id": run_id, "environment": "local_dev"}
            ):
                # Use astream with stream_mode="values" to capture state at every step
                async for state in app.astream(state_input, config=config, stream_mode="values"):
                    final_state = state

            # Update the span with the final output from MainState.response
            if final_state and final_state.get("response"):
                workflow_span.update(output=final_state["response"])
            else:
                workflow_span.update(output="Workflow completed but no response generated.")

        final_status = "success"
        logger.info("Workflow completed successfully.")

    except KeyboardInterrupt:
        logger.warning("\nWorkflow interrupted by user (Ctrl+C). Saving current progress...")
        final_status = "interrupted"
        
        # Pull the last saved state from Redis so we have context for the interruption
        last_snapshot = await app.aget_state(config)
        if last_snapshot:
            logger.info(f"Interrupted at step: {last_snapshot.metadata.get('step')}")

    except Exception as e:
        logger.error(f"Workflow Failed: {str(e)}")
        
        last_snapshot = await app.aget_state(config)
        # TODO: might not need crash report as finally is entered and its saved to database
        save_crash_report(e, last_snapshot.values if last_snapshot else None)
        final_status = "crashed"
        sys.exit(1)
        
    finally:
        logger.info("Starting post-run data persistence...")
        try:
            await persist_run_data(
                run_id=run_id,
                thread_id=thread_id,
                log_file_path=log_file_path,
                app=app,
                start_time=start_time,
                end_time=datetime.now(timezone.utc),
                status=final_status,
                metadata={"environment": "local_dev", "interrupted": final_status == "interrupted"}
            )
            logger.info("Data persistence completed.")

            langfuse = get_client()
            langfuse.flush()
            logger.info("Langfuse traces flushed.")
        except Exception as e:
            logger.error(f"Critical Error: Failed to persist run data: {e}")

        if final_status != "success":
            sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the DRG workflow on input text")
    parser.add_argument("input_text", help="The text to process through the DRG workflow")
    args = parser.parse_args()

    asyncio.run(main(args.input_text))