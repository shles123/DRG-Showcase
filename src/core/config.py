import os
from dotenv import load_dotenv


load_dotenv()


def _require_env_var(name: str) -> str:
    """Fetch ``name`` from the environment or raise a helpful error."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing environment variable '{name}'. Set it directly or provide it via a secrets manager/.env file."
        )
    return value


OPENAI_API_KEY = _require_env_var('OPENAI_API_KEY')
GOOGLE_API_KEY = _require_env_var('GOOGLE_API_KEY')
TAVILY_API_KEY = _require_env_var('TAVILY_API_KEY')
LANGSMITH_API_KEY = _require_env_var('LANGSMITH_API_KEY')
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
