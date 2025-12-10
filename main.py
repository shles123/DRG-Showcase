import sys
import json
import traceback
import asyncio
from datetime import datetime
from pydantic import BaseModel
from graph.builder import build_graph
from utils.logging_utils import get_logger
from utils.debug_utils import state_tracker, save_crash_report, custom_encoder
from utils.logging_utils import setup_llm_tracer

logger = get_logger(__name__)


async def main():
    """Main function to run the DRG application."""
    
    sample_text = """BREAKING Syrian Druze have burned the Israeli flag in the centre of Suweida ( Suwayda ) and fired on it for good measure. The Druze are now 
    looking for the individual who snuck it in. Syrian Druze hate Israel. Don’t believe the Mossad psyops. Unfortunately, some weak minded 
    individuals in Sweida are aligning with Israel, and Israel is trying to rely on them to further its agenda. Hopefully , the people 
    remain steadfast in their principles and reject any foreign interference.
    """
    
    setup_llm_tracer()
    state_input = {"input_text": sample_text}
    logger.info("Initializing DRG Cycle")

    try:
        logger.info("Starting workflow execution...")
        
        app = build_graph()
        config = {"recursion_limit": 100}

        result = await app.ainvoke(state_input, config=config)

        # print(json.dumps(result, indent=2, ensure_ascii=False, default=custom_encoder))
        logger.info("Workflow completed successfully.")

    except KeyboardInterrupt:
        logger.warning("Workflow interrupted by user.")
        sys.exit(1)

    except Exception as e:
        logger.error(f"Workflow Failed: {str(e)}")
        
        crash_file = save_crash_report(
            e,
            state_tracker.get_error_state(),
            state_tracker.current_state
        )
        
        logger.error(f"Detailed crash report saved to: {crash_file}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())