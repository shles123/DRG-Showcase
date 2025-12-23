import json
import traceback
from datetime import datetime
from pathlib import Path
from pydantic import BaseModel

# Stores the latest known state for debugging purposes
class StateTracker:
    def __init__(self):
        self.current_state = None
        self.last_error_state = None

    def update(self, state):
        self.current_state = state

    def capture_error_state(self):
        self.last_error_state = self.current_state
    
    def get_error_state(self):
        return self.last_error_state

state_tracker = StateTracker()

def custom_encoder(obj):
    """Convert pydantic models to json"""
    if isinstance(obj, BaseModel):
        return obj.model_dump(mode='json')
    if isinstance(obj, set):
        return list(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    return str(obj)

def save_crash_report(exception, error_state, current_state):
    """Saves a detailed crash report to a JSON file for debugging."""
    crash_dir = Path("logs")
    crash_dir.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = crash_dir / f"crash_{timestamp}.json"
    
    report = {
        "timestamp": timestamp,
        "error_message": str(exception),
        "traceback": traceback.format_exc(),
        "error_state": error_state.dict() if error_state else None,
        "last_known_state": current_state.dict() if current_state else None,
        "logs_location": "Check the 'logs/' directory in the project root for full execution traces."
    }
    
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False, default=custom_encoder)
    
    return filename
