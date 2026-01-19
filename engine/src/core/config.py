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
BACKEND_API_URL = _require_env_var('BACKEND_API_URL')

# LLM Provider Selection (gemini, openai)
LLM_PROVIDER = os.getenv('LLM_PROVIDER', 'gemini')

# CORS Configuration (comma-separated list of allowed origins, defaults to * for development)
CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')

# Redis connection pool size
REDIS_MAX_CONNECTIONS = int(os.getenv('REDIS_MAX_CONNECTIONS', '20'))

# Server configuration
SERVER_HOST = os.getenv('SERVER_HOST', '0.0.0.0')
SERVER_PORT = int(os.getenv('SERVER_PORT', '8000'))
