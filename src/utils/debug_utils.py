from typing import Optional, Any
from graph.state_types import MainState

class StateTracker:
    def __init__(self):
        self.current_state: Optional[MainState] = None
        self.error_state: Optional[MainState] = None
    
    def update(self, state: MainState):
        """Update current state"""
        import copy
        self.current_state = copy.deepcopy(state)
    
    def capture_error_state(self):
        """Capture state when error occurs"""
        if self.current_state:
            import copy
            self.error_state = copy.deepcopy(self.current_state)
    
    def get_error_state(self):
        """Get state at time of error"""
        return self.error_state

# Global instance
state_tracker = StateTracker()