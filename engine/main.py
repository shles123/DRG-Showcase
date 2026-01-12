import sys
import asyncio
import uuid
from datetime import datetime, timezone
from dotenv import load_dotenv
from langfuse.langchain import CallbackHandler
from langfuse import get_client
from graph.builder import build_graph
from utils.logger import get_logger, setup_llm_tracer, save_crash_report
from storage.ingestor import persist_run_data
from storage.database import init_db

load_dotenv()
logger = get_logger(__name__)


async def main():
    """Main function to run the DRG application."""
    await init_db()

    sample_text = """May God's curse be upon the Jews. O Lord, take revenge on them and show us Your might against them, O God."""
    
    tracer, log_file_path = setup_llm_tracer()
    
    state_input = {"input_text": sample_text}
    run_id = str(uuid.uuid4())
    thread_id = run_id
    
    langfuse_handler = CallbackHandler()
    
    logger.info(f"Initializing DRG Cycle (Run ID: {run_id})")
    
    final_status = "failed" # Default to failed until success

    try:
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
        # Use astream with stream_mode="values" to capture state at every step
        async for _ in app.astream(state_input, config=config, stream_mode="values"):
            pass
        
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
    asyncio.run(main())