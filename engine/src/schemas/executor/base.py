from typing import Any
from pydantic import BaseModel


class ExecutorOutputSchema(BaseModel):
    """Executor output wrapper containing only subskill results."""
    subskill_outputs: list[dict[str, Any]]
