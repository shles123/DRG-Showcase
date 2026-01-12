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
LANGFUSE_PUBLIC_KEY = _require_env_var('LANGFUSE_PUBLIC_KEY')
LANGFUSE_SECRET_KEY = _require_env_var('LANGFUSE_SECRET_KEY')
LANGFUSE_BASE_URL = _require_env_var('LANGFUSE_BASE_URL')
REDIS_URL = _require_env_var('REDIS_URL')
DATABASE_URL = _require_env_var('DATABASE_URL')
