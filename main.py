import sys
import json
import traceback
import asyncio
from datetime import datetime
from pydantic import BaseModel
from graph.builder import build_graph
from utils.logging_utils import in_memory_handler, get_logger
from utils.debug_utils import state_tracker

logger = get_logger(__name__)

def save_crash_report(exception, error_state, current_state):
    """Saves a detailed crash report to a JSON file for debugging."""
    crash_dir = Path("crash_reports")
    timestamp = datetime.now().strftime("%b%d_%H-%M-%S")
    filename = crash_dir / f"crash_report_{timestamp}.json"
    
    report = {
        "timestamp": timestamp,
        "error_message": str(exception),
        "traceback": traceback.format_exc(),
        "error_state": error_state.dict() if error_state else None,
        "last_known_state": current_state.dict() if current_state else None,
        "logs": in_memory_handler.logs 
    }
    
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=custom_encoder)
    
    return filename

def custom_encoder(obj):
    """Convert pydantic models to json"""
    if isinstance(obj, BaseModel):
        return obj.model_dump(mode='json')
    if isinstance(obj, set):
        return list(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)


async def main():
    """Main function to run the DRG application."""
    
    sample_text = """
    BREAKING Syrian Druze have burned the Israeli flag in the centre of Suweida ( Suwayda ) and fired on it for good measure. The Druze are now 
    looking for the individual who snuck it in. Syrian Druze hate Israel. Don’t believe the Mossad psyops. Unfortunately, some weak minded 
    individuals in Sweida are aligning with Israel, and Israel is trying to rely on them to further its agenda. Hopefully , the people 
    remain steadfast in their principles and reject any foreign interference.
    """
    
    state_input = {"input_text": sample_text}
    logger.info("Initializing DRG Cycle")

    try:
        app = build_graph()
        in_memory_handler.reset()
        logger.info("Starting workflow execution...")

        result = await app.ainvoke(state_input)

        print(json.dumps(result, indent=2, ensure_ascii=False, default=custom_encoder))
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