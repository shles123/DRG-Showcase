import sys
import asyncio
from dotenv import load_dotenv
from graph.builder import build_graph
from utils.logger import get_logger, setup_llm_tracer, save_crash_report

load_dotenv()
logger = get_logger(__name__)


async def main():
    """Main function to run the DRG application."""
    
    sample_text = """May God's curse be upon the Jews. O Lord, take revenge on them and show us Your might against them, O God."""
    
    setup_llm_tracer()
    state_input = {"input_text": sample_text}
    logger.info("Initializing DRG Cycle")

    try:
        logger.info("Starting workflow execution...")
        
        app = build_graph()
        config = {"recursion_limit": 75, "configurable": {"thread_id": "1"}}

        await app.ainvoke(state_input, config=config)
        logger.info("Workflow completed successfully.")

    except KeyboardInterrupt:
        logger.warning("Workflow interrupted by user.")
        sys.exit(1)

    except Exception as e:
        logger.error(f"Workflow Failed: {str(e)}")
        
        # Retrieve the last checkpointed state from the graph
        last_state = app.get_state(config).values
        crash_file = save_crash_report(e, last_state)
        
        logger.error(f"Detailed crash report saved to: {crash_file}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())